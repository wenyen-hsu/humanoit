# 流程紀錄：換髮型、服裝、身材，再用 Tripo MCP 綁骨骼做動作

2026-12-21 在這台 Mac 上實際做完一次的紀錄。成果放在專案外的 `./work/`，人物相關的圖和模型不放進這個 repo。

## 結果

- **人物：** 以 Petite 01 為底，換上金色層次波浪長髮、Tour 整套服裝，身材加寬。
- **成品：** `demo-character-rigged-animated.glb`，8.8 萬面、已貼圖、已綁骨骼，內含 `walk`（2.3 秒）和 `wave_goodbye_01`（6.6 秒）兩段動作。
- **Humanoit 專案檔：** `demo-character.humanoit`，可用編輯器的 Open 開啟。沒有動到 `~/Humanoit/Projects` 裡原有的專案。
- **已知瑕疵：** 右肩附近有一小塊被拉長的三角面，是自動綁骨骼的權重問題。第二段動作實際是坐姿，裙子在坐姿會穿模。頭髮是髮片，貼圖後看起來是一片片的。

## 流程

### 1. 在編輯器裡改人物

啟動方式見 [操作教學](mcp-tutorial.zh-TW.md)。以下都在 <http://127.0.0.1:5848/editor> 操作。

1. **髮型：** 左側 **Hair → Library**，按 **Apply Shadow Blonde · Layered Waves**。
2. **服裝：** 左側 **Clothing → Library**，在 After Hours 按 **Wear outfit · Tour**。整套會取代原本的衣服。
3. **身材：** 左側 **Body → Params → Proportions**，這次設定：Shoulder span 12、Upper arm width 14、Rib width 12、Waist width 16、Hip width 20、Thigh width 18、Calf width 12。衣服會自動重新貼合。
4. **存專案：** **Export → Editable project**。

**用 Flow MCP 設計髮型（選用）：** **Hair → Generate**，輸入髮型描述，按 **Generate with Nano Banana**。這次生出一張黑色短髮的參考照，花了 50 秒，Flow 點數沒有變動。要把這張圖變成 3D 頭髮需要另外下載 SAFE-Hair 套件（約 1.5 GB，授權限內部非商業研究），這次沒有下載，所以改用內建髮型。

### 2. 匯出

1. **Export → Surface model**，得到 `Petite-01.obj`（這次是 116 MB、79 萬面、16 個部件）。
2. 相機選 **Front**，按視窗上方的相機圖示 **Capture PNG**，存成 `front.png`。再選 **Back** 拍一張 `back.png`。這兩張是之後貼圖的參考圖。

### 3. 在本機先精簡模型（重要）

直接上傳原始 OBJ 行不通：

- 檔案超過 Tripo 的 100 MB 上限。
- 去掉法線和 UV 壓到 26 MB、62 萬面後可以上傳，但用 Tripo 重拓撲降到 5 萬面，模型被削成碎片，手臂幾乎消失。貼圖和綁骨骼雖然都顯示成功，成品不能用。

可行的做法是用 Blender 在本機處理，每個部件各自降面，不經過 Tripo 重拓撲：

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --python reduce.py -- Petite-01.obj demo-character-88k.obj
```

`reduce.py` 在成果資料夾裡，做三件事：

- **只留 7 個部件：** 身體、兩顆眼球、頭髮、上衣、裙子、靴子。
- **去掉的部件：** 牙齒、眉毛、睫毛、絲襪、網紗長袖、腰鍊、頸鍊、項鍊、眼鏡。絲襪和網紗長袖靠貼圖呈現。
- **各自降面：** 身體 2.8 萬、上衣 1 萬、裙子 0.8 萬、靴子 1 萬、眼球各 600，頭髮不降（3.1 萬）。合計 88,023 面、3.5 MB。

頭髮降面會變成一堆線段，所以保持原樣。

### 4. 上傳到 Tripo、貼圖、綁骨骼

```sh
node scripts/tripo-mcp.mjs faces demo-character-88k.obj          # 免費，確認面數
node scripts/tripo-mcp.mjs import demo-character-88k.obj --yes   # 約 25 秒，得到模型 id
```

**貼圖** 不在 `scripts/tripo-mcp.mjs` 裡，這次由 Claude 直接呼叫 Tripo MCP 工具：

1. `tripo_create_image_upload_grant` 兩次，把 `front.png`、`back.png` 用 PUT 上傳。
2. `tripo_texture_model`，參數 `images: {front, back}`、`texture_quality: standard`、`delight: false`。約 50 秒完成，得到貼圖後的模型 id。

也可以在 Tripo Studio 網頁對匯入的模型做同樣的貼圖。

```sh
node scripts/tripo-mcp.mjs rig <貼圖後的模型 id> --yes          # 約 100 秒，一次成功
```

### 5. 套用動作並匯出

這兩步同樣由 Claude 直接呼叫 Tripo MCP 工具：

1. `tripo_list_motion_presets`（`topology: biped`）列出可用動作。
2. `tripo_retarget_model`，`motion_source: preset`，一次一個：`preset:biped:walk`、`preset:biped:wave_goodbye_01`。各約 10 秒。
3. `tripo_export_model`，`format: glb`，`animations` 填上兩個動作的任務 id。
4. `tripo_get_model_export` 取得下載連結並下載。

Tripo 匯出的 GLB 有 meshopt 壓縮，Blender 可以直接開。成果資料夾裡的 GLB 已經解壓成一般 GLB。

## 這次送出的 Tripo 任務

| 步驟 | 次數 | 說明 |
| --- | --- | --- |
| 匯入 | 2 | 第一次是 62 萬面的版本 |
| 重拓撲 | 1 | 結果是碎片，沒有採用 |
| 貼圖 | 2 | 第一次貼在碎片模型上 |
| 綁骨骼 | 2 | 兩次都成功；第一次的模型不能用 |
| 動作 | 2 | walk、wave_goodbye_01 |
| 匯出 | 3 | 兩次用來檢查模型，一次是成品 |

第一輪的重拓撲、貼圖、綁骨骼各一次是浪費掉的。Tripo MCP 沒有提供查詢點數餘額的工具，實際扣了多少要到 Tripo Studio 看。Flow 的點數前後都是 1043。

## 學到的事

- **面數確實是綁骨骼失敗的關鍵。** 48.8 萬面失敗三次；這次 8.8 萬面和 5 萬面都一次成功。
- **不要用 Tripo 重拓撲處理多部件的穿衣人物。** 62 萬面降到 5 萬面會碎掉。先在本機逐部件降面，再上傳。
- **貼圖參考圖用編輯器的正面和背面截圖效果很好。** 上衣圖案、格紋裙、絲襪都有還原。
- **每一步做完都要下載模型看一眼。** Tripo 的任務狀態是 success 不代表模型可用，第一輪就是這樣。
- **編輯器的 Export 是瀏覽器下載。** 在被自動化工具控制的 Chrome 裡下載會被擋掉，一般使用不受影響。

## 還沒做的

- 貼圖、動作、匯出三步還沒有做進 `scripts/tripo-mcp.mjs`。
- 沒有把成品匯回 Humanoit。
- 右肩的權重瑕疵和頭髮的髮片外觀沒有修。

## 授權提醒

編輯器的匯出視窗寫明：GLB 和 OBJ 使用 Epic 的幾何資料。這次把它上傳到 Tripo 處理，和你先前自己上傳 Petite 01 的做法相同；對外發布或商用前請先確認 Epic 和 Tripo 的條款。

## 2026-12-22 補充：保留 Humanoit 的頭和骨骼，只用 Tripo 換衣服花紋

上面的流程把整個人物交給 Tripo 重貼圖，頭髮和臉會變差。改成下面的做法後，頭、頭髮、骨骼都維持 Humanoit 的輸出，Tripo 只處理單件衣服的花紋。

1. 編輯器 Export → Game-ready GLB。會跳出 Epic 發行者協議視窗，要使用者本人同意。匯出的 GLB 有 52 根 Mixamo 骨骼、臉部 52 個表情形狀，每件衣服是獨立網格，沒有動作。
2. 用 Blender 取出單件衣服（這次是 Tour tee，29,422 頂點），去掉骨架後存成 GLB，並算出正面、背面圖。
3. 用 Flow 以正面、背面圖為底，產生新花紋的參考圖。Flow 視窗沒有開專案時會回 400，先用 Flow MCP 的 flow_new_project 開一個（免費）。
4. `node scripts/tripo-mcp.mjs import tee.glb --yes` 匯入 Tripo，再用 tripo_texture_model（images front/back、detailed、delight false）貼圖，匯出 GLB。
5. Blender：把 Tripo 的模型依包圍盒縮放平移對齊原衣服（三軸比例一致，對齊後包圍盒完全相同），在原衣服上新增一組不重疊的 UV，從 Tripo 模型烘焙底色到 4096 貼圖，接到原本每個材質的底色，再整個匯出 GLB。

實測結果（任務：匯入 <id>、貼圖 <id>、匯出 1 次）：

- 花紋成功換到人物身上，骨骼 52 根、表情形狀、頭和頭髮都沒變。
- 錦鯉出現在背面：Tripo 認定的正面和這個 GLB 相反，下次要把 front、back 兩張圖對調。
- Tripo 把衣服拆成 5 個部件，貼圖是 512 到 2048 像素，不是 4K；海浪紋比 Flow 的參考圖凌亂。
- 原衣服的 UV 是各片重疊的布紋 UV，不能直接拿來放整件花紋，所以才需要新增一組 UV。
- Blender 重新匯出後檔案從 98 MB 變成 136 MB。

### 第二輪：瘦高人物，T 恤換扶桑花、短裙換皮革

- 人物用 Humanoit 的 MCP 工具調整：身高 180 公分，肩、手臂、肋、腰、臀、大腿、膝、小腿的比例各收 4% 到 12%；移除眼鏡、項鍊、頸鍊、腰鍊、網紗上衣、絲襪，留下 T 恤、短裙、靴子。
- T 恤：Flow 產生正面、背面的扶桑花參考圖，貼圖時 front、back 對調，花紋正反面位置正確，圖案清楚。任務：匯入 <id>、貼圖 <id>。
- 短裙：不用參考圖，prompt_text 寫黑色皮革百褶短裙。烘焙後把粗糙度設 0.36、拿掉布紋法線。任務：匯入 <id>、貼圖 <id>。
- Tripo 回傳的貼圖：T 恤 5 塊（512 到 2048 像素），短裙 2 塊（1024 和 4096 像素）。
- 匯出的 GLB 裡，編輯器看到的 T 恤印花和格紋都沒有帶出來，衣服是素色的 128 像素貼圖。

編輯器的衣服貼圖工具（humanoit_set_garment_map）每邊上限 512 像素，所以高解析度花紋只能放在匯出後的 GLB 上。

### 第三輪：加上頭部掃描（換成瘦長臉）

- Flow：正面和左側面光頭照。第一次的側面照失敗（Flow 回報選單沒打開），重試成功。
- Tripo：經 Humanoit 的 /api/humanoit/wizard/scan 送出，任務 <id>，110 秒，98 MB。
- 貼合：編輯器的 humanoit_fit_head 試了十多組標記都被動作安全檢查擋下；改用 scripts/precision/fit-reference.mjs（--turn 270、--guard-motion、--refine），平均誤差 0.40 公釐、動作警告 0 個，再從 Face files 匯入 candidate.face.json。
- 匯出：匯出視窗卡在「Writing animation rig…」（rig-export.js 第 248 行讀到空值），重新整理分頁後用 humanoit_export 成功，83 MB。
- 衣服貼圖沿用第二輪 Tripo 的結果，重新烘焙到新匯出的人物上，比例和第二輪相同。
- Blender 算圖時把頭髮、睫毛、眉毛的材質改成 dithered 透明，頭髮才不會糊成一片。
- 放進 ~/Humanoit/Projects 的檔案：mcp-demo-head-scan.glb、mcp-demo-game2.glb。

## 第四輪：讓人物走路（2026-12-22）

1. **直接丟 Tripo 套動作：失敗。** 把 Humanoit 的 Game-ready GLB（52 根 `mixamorig` 骨頭）縮到 25 MB 後用 `tripo_import_model` 匯入成功，但 `tripo_retarget_model`（`preset:biped:walk`）回傳 `fail`，沒有原因。Tripo 只接受自己綁的骨架。
2. **可行的做法：在 Blender 轉動作。** 拿一個 Tripo 自己綁骨、帶 `walk` 動作的 GLB 當來源，逐格把世界空間的骨頭旋轉轉到 Humanoit 骨架上（來源是 T 姿勢、目標是 A 姿勢，手臂和腿先對齊方向），髖部位移依身高比例縮放。手指不轉。
3. 指令：`WORK=<資料夾，內含 src.glb> FINAL=<Humanoit GLB> Blender -b --python demo-walk-retarget.py -- full inplace`，再用 ffmpeg 把 `fr/` 的圖合成影片。
4. Tripo 的 `wave_goodbye_01` 是坐著揮手，不適合站立人物。衣服只跟骨架動，沒有布料模擬。

## 2026-12-23：成果檔已清掉

影片、截圖、GLB 等成果已移到垃圾桶。`./work/` 只留重現用的 Blender 腳本（`demo-extract.py`、`demo-bake-and-turntable.py`、`demo-walk-retarget.py`）和中文筆記。上文提到的成果檔名是當時的紀錄。
