# 重現指南：Humanoit 接上 Flow MCP 與 Tripo MCP

這個資料夾記錄怎麼從零重現這份修改和三個實測（換衣服花紋、換臉、讓人物走路）。成果檔（影片、截圖、GLB）都沒有保留，照這裡的步驟可以重做。

## 從 clone 開始

```sh
git clone https://github.com/wenyen-hsu/humanoit.git
cd humanoit
git switch mcp-repro        # 程式碼 + 本資料夾；只要程式碼用 feat/mcp-providers
npm ci
```

還需要自己準備的東西（都不在 repo 裡）：

- **Humanoit 的角色套件**：用官方 Companion 安裝後會在 `~/Humanoit/PrivateAssets/Companion/Packages`。
- **Flow MCP**：照下方「第一次設定」安裝並登入 Google。需要有 Google Flow 的訂閱。
- **Tripo Studio 帳號**：在設定頁登入。貼圖、匯入、頭部生成會扣 Tripo 點數。
- **Blender**（實測用 5.2）和 **ffmpeg**：換衣服花紋和走路影片要用。

## 本資料夾的檔案

| 檔案 | 內容 |
| --- | --- |
| `README.md` | 本頁：設定、三個流程的步驟、限制、驗證狀態 |
| `tutorial.zh-TW.md` | 設定頁切換、Tripo 匯入／降面／綁骨骼的逐步操作和實際輸出 |
| `character-workflow.zh-TW.md` | 四輪實測的紀錄：做了什麼、哪裡失敗、怎麼修 |
| `blender/demo-extract.py` | 從 Game-ready GLB 取出單件衣服、算正面背面圖 |
| `blender/demo-bake-and-turntable.py` | 把 Tripo 的貼圖烘焙回原衣服、算 360 度圖 |
| `blender/demo-walk-retarget.py` | 把 Tripo 的走路動作轉到 Humanoit 骨架上並算圖 |

三支 Blender 腳本開頭的路徑是實測時的寫法（`./work`），用之前先改成自己的檔案位置。執行方式：`Blender -b --python <腳本>`。

### 讓人物走路

Humanoit 匯出的 GLB 沒有動作，而且 **Tripo 不接受 Humanoit 的骨架**：匯入成功，但套動作的任務會失敗、沒有原因。可行的做法：

1. 另外準備一個 Tripo 自己綁骨、帶 `walk` 動作的 GLB（`node scripts/tripo-mcp.mjs rig` 之後用 Tripo MCP 的 `tripo_retarget_model` 套 `preset:biped:walk`，再匯出）。存成 `work/src.glb`。
2. `WORK=work FINAL=<Humanoit 的 GLB> Blender -b --python blender/demo-walk-retarget.py -- full inplace`
3. `ffmpeg -framerate 24 -i work/fr/f%04d.png -c:v libx264 -pix_fmt yuv420p walk.mp4`

手指不會動；衣服只跟著骨架，沒有布料模擬。Tripo 的 `wave_goodbye_01` 是坐著揮手，不適合站立人物。

---

## 這份修改：Flow MCP 與 Tripo MCP

這份副本以 Humanoit 1.2.0（commit `b995bd4`）為基礎，替 Nano Banana（Gemini）和 Tripo 各加了一種不需要 API 金鑰的連線方式。原本的 API 金鑰接法完整保留，可以隨時切回。修改在 fork 的 `feat/mcp-providers` 分支，並已向上游送出 PR #91。

### 專案是什麼

Humanoit 是在瀏覽器裡編輯 3D 人物的工具：身體、臉、頭髮、服裝、姿勢和匯出都在同一個分頁完成。需要 AI 的地方有三處，都會用到 Nano Banana 生圖或 Tripo 把圖轉成 3D 模型：

- **New Human**（Open wizard）：生成人物參考圖、掃描頭部。
- **Hair Studio**：生成髮型概念圖和髮型 3D 形狀。
- **唇紋**：生成唇部高度圖。

### 改了什麼

| 項目 | 原本 | 現在 |
| --- | --- | --- |
| Nano Banana 生圖 | 只能用 Gemini API 金鑰 | 可選 **API key** 或 **Flow MCP** |
| Tripo 掃描 | 只能用 Tripo API 金鑰 | 可選 **API key** 或 **Tripo MCP** |
| 設定畫面 | 只有金鑰欄位 | 多一個 **Connection** 選單，旁邊顯示目前用的是哪一種 |

- **在哪裡切換：** Settings → Integrations → Nano Banana 或 Tripo 的 **Connection** 選單。New Human、Hair Studio、唇紋都跟著這個選擇走。
- **切回金鑰：** 切到 MCP 不會刪掉已存的金鑰，改回 API key 就能直接用。
- **Flow MCP：** 透過安裝在 `~/flow-mcp` 的 [flow-mcp](https://github.com/GTAI-1/flow-mcp)（第三方工具，不是 Google 官方）操作一個獨立的 Flow Chrome 視窗。只生成 0 點的圖，Flow 報價超過 0 就不會送出。裝在別處時設環境變數 `HUMANOIT_FLOW_MCP`。
- **Tripo MCP：** 連到 Tripo 官方的 MCP（`https://msapi.tripo3d.ai/mcp`），用的是個人 Tripo Studio 帳號。在設定頁按 **Sign in to Tripo** 登入，登入資訊存在 `~/Library/Application Support/Humanoit/tripo-mcp.json`。
- **模型轉檔：** Tripo Studio 匯出的 GLB 有壓縮，Humanoit 原本讀不進去，所以下載後會先在本機解壓成一般 GLB 再交給後續流程。

### 第一次設定

1. **安裝 Flow MCP**（只需一次；實測時用的是 commit `58487db`）：

   ```sh
   git clone https://github.com/GTAI-1/flow-mcp ~/flow-mcp
   cd ~/flow-mcp && npm ci --ignore-scripts && npm run build
   npm run login
   ```

   `npm run login` 會開一個獨立的 Chrome 視窗，在裡面登入 Google，再開啟或建立一個 Flow 專案。
2. **啟動編輯器**：見下方「怎麼啟動」。
3. **切換連線**：Settings → Integrations → Nano Banana，Connection 選 **Flow MCP** 後存檔；Tripo 頁選 **Tripo MCP** 後存檔。
4. **登入 Tripo**：在 Tripo 頁按 **Sign in to Tripo**，瀏覽器會開啟 Tripo 的授權頁，同意後回到設定頁會顯示已登入。要登出按 **Sign out**。

### 日常使用

- **生圖**：New Human、Hair Studio 或唇紋照原本的方式操作。選 Flow MCP 時，圖由 Flow 的 Chrome 視窗生成，約需數十秒到數分鐘，期間那個視窗要開著。
- **掃描／3D 形狀**：照原本的方式操作。選 Tripo MCP 時會扣 Tripo Studio 帳號的點數，不是 API 平台的點數。
- **確認目前用哪一種**：設定頁 Connection 選單旁的文字，例如「Using Flow MCP」；改了還沒存時會顯示「switches to … on save」。
- **切回金鑰**：Connection 改回 **API key** 後存檔。
- **常見提示**：
  - 「Sign in to Google and open a Flow project…」：Flow 視窗沒登入或沒開專案。
  - 「Sign in to Tripo MCP in Settings → Tripo.」：Tripo 還沒登入或登入已失效。
  - 參考圖超過 3 張：減少參考圖，或暫時切回 API key。

### 用 Tripo MCP 匯入、降面、綁骨骼

逐步操作和實際輸出見 [操作教學](tutorial.zh-TW.md)。從換髮型、服裝、身材到綁骨骼做動作的完整一次見 [流程紀錄](character-workflow.zh-TW.md)。

**多部件的穿衣人物不要用 Tripo 重拓撲。** 實測 62 萬面降到 5 萬面會碎掉。先在本機用 Blender 逐部件降到合計約 8.8 萬面，再匯入、貼圖、綁骨骼。

編輯器裡沒有綁骨骼的按鈕，這些步驟用命令列跑，帳號和登入與設定頁的 Tripo MCP 相同：

```sh
node scripts/tripo-mcp.mjs status <任務 id>                        # 免費，只讀取
node scripts/tripo-mcp.mjs faces <model.obj>                       # 免費，在本機數面數
node scripts/tripo-mcp.mjs import <model.obj> --yes                # 上傳並匯入
node scripts/tripo-mcp.mjs remesh <模型 id> --faces 50000 --yes     # 未貼圖模型降面
node scripts/tripo-mcp.mjs low-poly <模型 id> --faces 20000 --yes   # 已貼圖模型降面
node scripts/tripo-mcp.mjs rig <模型 id> --remesh 50000 --yes       # 先降面再綁骨骼
```

- **沒有 `--yes` 就不會送出。** 指令只列出會送出哪些步驟，並提醒可能扣點。
- **重拓撲不會自動發生。** 只有加了 `--remesh` 才會做。`rig` 沒加時會提醒：48.8 萬面的模型綁骨骼連續失敗，同一個人物降到約 8.8 萬面後成功。
- **順序有限制。** Tripo 的重拓撲只接受還沒貼圖的模型，上限 5 萬面；已貼圖的模型要改用 `low-poly`（三角面上限 2 萬）。對已貼圖的模型下 `remesh` 或 `rig --remesh`，指令會先免費查詢並停下，不會送出。貼圖這一步不在這個工具裡。
- **重複執行同一個指令不會重複扣點。** 同樣的指令會找回第一次的任務；要真的重送一次才加 `--new`。
- **失敗時會顯示** 任務狀態、任務 id、類型、結束時間，以及 Tripo 有回的原因；Tripo 沒給原因時會明說「Tripo gave no reason」。

### 用 Flow MCP 和 Tripo MCP 換衣服的花紋和材質

這個做法保留 Humanoit 輸出的頭、頭髮和骨骼，只把單件衣服交給 Tripo 重畫貼圖。2026-12-22 用一個瘦高的人物實測過：T 恤換成扶桑花圖案，短裙換成黑色皮革。

各自的分工：

- **Humanoit**：人物、頭髮、衣服的款式和垂墜、骨骼。
- **Flow MCP**：產生新花紋的參考圖。
- **Tripo MCP**：依參考圖或一句文字，在同一件衣服的形狀上重畫貼圖。
- **Blender**（本機，免費）：取出衣服、把 Tripo 的貼圖烘焙回原本的模型。

Tripo 只改貼圖，不改衣服的形狀。要換款式，得在 Humanoit 的 Clothing 裡換衣服。

步驟：

1. **做人物。** 在編輯器調身材、穿好衣服。也可以把編輯器和 Claude 配對後用 Humanoit 自己的 MCP 工具調（見下一節）。
2. **匯出。** Export → Game-ready GLB。第一次會跳出 Epic 發行者協議的視窗，要你本人按同意。匯出的 GLB 有 52 根 Mixamo 命名的骨頭和臉部表情形狀，每件衣服是獨立網格，沒有動作。編輯器裡看到的衣服印花不會跟著匯出，衣服貼圖只有 128 像素的素色。
3. **取出衣服。** 用 Blender 把要換的那件衣服單獨存成 GLB（去掉骨架），並算出正面和背面圖。
4. **產生參考圖。** 把正面、背面圖交給 Flow，請它保持衣服外形、只換花紋。Flow 視窗沒有開專案時會回 400，先開一個專案。
5. **Tripo 貼圖。** `node scripts/tripo-mcp.mjs import 衣服.glb --yes` 匯入，再用 Tripo MCP 的 `tripo_texture_model` 貼圖，最後用 `tripo_export_model` 匯出 GLB。貼圖和匯出還沒有包進指令列工具，目前是直接呼叫 Tripo MCP 工具。
   - 用參考圖：`images` 給 front 和 back。Tripo 認定的正面和 Humanoit 匯出的相反，所以 **front 要給背面那張圖，back 要給正面那張**。
   - 用文字：`prompt_text` 寫材質，例如黑色皮革百褶短裙。
6. **烘焙回去。** 在 Blender 把 Tripo 的模型依包圍盒縮放、平移對齊原衣服（實測三軸比例一致，對齊後完全重合）。在原衣服上新增一組不重疊的 UV，把 Tripo 的底色烘焙成 4096 像素的貼圖，接到原本每個材質的底色。皮革這類材質另外把粗糙度調低、拿掉原本的布紋法線。
7. **匯出成品。** 從 Blender 匯出整個人物的 GLB。骨骼、權重、表情形狀都還在。

要注意的地方：

- **大圖案效果好，細密的規律花紋會走樣。** Tripo 是照參考圖重新畫，不是把圖貼上去。第一次測試的細海浪紋變得凌亂，改用大朵扶桑花就清楚。
- **解析度沒有到標示的 4K。** 選 detailed 等級時，Tripo 把 T 恤拆成 5 塊，每塊 512 到 2048 像素；短裙的主要部件是 4096 像素。
- **原衣服的 UV 是各片重疊的布紋 UV**，放不了整件的花紋，所以一定要新增一組 UV。
- **編輯器裡的衣服貼圖每邊上限 512 像素**（`humanoit_set_garment_map` 的限制），高解析度花紋只能放在匯出後的 GLB 上，放不回編輯器。
- **不要把整個人物交給 Tripo 重貼圖。** 頭髮會變成不透明的片狀，臉也會變粗。
- **Tripo 的動作只能套在 Tripo 自己綁的模型上。** 這個 GLB 用的是 Humanoit 的骨架，動作要另外用 Mixamo 相容的動作檔，或在 Humanoit 的 Animation 裡做。
- **每件衣服會用掉 Tripo 的匯入、貼圖、匯出各 1 次。** Tripo MCP 沒有查點數餘額的工具。

完整的實測紀錄在 [docs/mcp-character-workflow.zh-TW.md](character-workflow.zh-TW.md)。

### 用 Flow MCP 和 Tripo MCP 換臉（頭部掃描）

2026-12-22 實測過一次：把人物的臉換成更瘦長的臉型。Tripo 提供的是頭的形狀，成品仍是 Humanoit 的頭，表情和骨骼都保留；膚色和五官的貼圖不會跟著照片變。

1. **Flow 產生臉的照片。** 一張正面、一張左側面的光頭照，中性表情。側面那張用正面照當參考，請 Flow 維持同一個人。
2. **Tripo 生成頭部模型。** 用 Humanoit 的頭部掃描接口送出（`POST /api/humanoit/wizard/scan`，`nodeId: "head"`，`images` 給 front 和 left），再用 `/api/humanoit/wizard/poll` 取回 GLB。設定切到 Tripo MCP 時，這個接口會走 Tripo MCP。實測 110 秒，回傳 98 MB 的模型。新人物精靈在你確認十張視圖後做的就是這件事。
3. **貼合。** 用 Humanoit 的命令列工具：

   ```sh
   node scripts/precision/fit-reference.mjs 掃描.glb --turn 270 --out study/source
   # 打開 study/source/overview.png，把七個標記點的像素座標填進 marks.json
   node scripts/precision/fit-reference.mjs 掃描.glb --marks study/source/marks.json --guard-motion --refine --out study/fit
   ```

   七個點是四個眼角、鼻尖、鼻底、下巴前緣。`--turn` 選到正面朝前為止（這次是 270）。實測結果：平均誤差 0.40 公釐，動作警告 0 個。
4. **載入編輯器。** Face → Precision → Face files → Import face，選 `study/fit/candidate.face.json`。
5. **匯出。** 和換衣服一樣匯出 Game-ready GLB，再接後面的衣服貼圖步驟。

要注意的地方：

- **編輯器的 MCP 工具 `humanoit_fit_head` 這次沒有成功。** 同一顆掃描試了十多組標記，每次都因為眨眼或往上看的安全檢查不過而不給套用（`fitId` 是空的）。命令列工具用預設人物當基準，同一組標記就通過。原因還沒查清楚。
- **換臉後從匯出視窗匯出曾經卡住。** 畫面停在「Writing animation rig…」，主控台有 `Cannot read properties of null (reading 'byteLength')`。重新整理分頁後，改用 MCP 的 `humanoit_export` 匯出成功。只發生過一次，沒有再重現。
- **掃描檔要放在 Projects 資料夾**（`~/Humanoit/Projects`）才能被 MCP 工具讀到，而且要開「專案檔案」權限。命令列工具沒有這個限制。
- **需要私有角色套件**，命令列工具執行時要設 `HUMANOIT_PACKAGES_ROOT`。

### 把編輯器和 Claude 配對

Humanoit 自己也有 MCP 伺服器（`mcp/server.mjs`），配對後可以用工具調身材、穿脫衣服、做自訂版型、匯入衣服和擷取畫面。實測連上後有 52 個工具。

1. 編輯器 Settings → Integrations → AI assistant (MCP)，勾選需要的權限，按 **Enable MCP**，再按 **Copy instructions**。
2. 把複製的那行貼給在這台電腦上執行的助理。裡面有啟動指令和一組五分鐘內有效的一次性配對碼。
3. 助理呼叫 `humanoit_pair` 之後，編輯器顯示已連線。關掉 Settings 才能編輯。

權限分三種：編輯器控制、視圖擷取、專案檔案。存檔、開專案和頭部掃描需要第三種。這次實測只開了前兩種。詳細說明見 [docs/browser-and-mcp.md](../browser-and-mcp.md)。

### 怎麼啟動

這台 Mac 的角色套件在 Companion 的資料夾裡，所以啟動時要指過去：

```sh
HUMANOIT_PACKAGES_ROOT="$HOME/Humanoit/PrivateAssets/Companion/Packages" npm run dev:backend
```

然後開 <http://127.0.0.1:5848/editor.html>。不指定這個路徑時，編輯器會顯示「Local character data required」。

用 Flow MCP 前，Flow 專用的 Chrome 視窗要登入 Google 並開著一個 Flow 專案。那個視窗和平常用的 Chrome 不共用登入狀態；視窗沒開時在 `~/flow-mcp` 執行 `npm run login`。

### 已知限制

- Flow 每張圖最多帶 3 張參考圖（API 金鑰可到 14 張），超過會提示改用金鑰。
- Flow MCP 靠操作網頁運作，Flow 改版時可能失效；生成期間不要關閉或操作那個 Chrome 視窗。
- Tripo 對失敗的任務只回 `fail`，不附原因。2026-12-21 三次綁骨骼失敗的任務紀錄裡都沒有任何錯誤欄位，所以畫面上只能顯示任務 id 和「Tripo gave no reason」。
- Tripo 的登入每 15 分鐘到期一次，由程式自動換新並寫回 `tripo-mcp.json`。同時有兩個程式（例如編輯器和命令列工具）在同一秒換新時，其中一個仍可能被 Tripo 拒絕，這時按設定頁的 **Sign in again**；原本存的登入不會被清掉。
- Tripo MCP 的模型要多一步「匯出」才能下載，這一步是否另外扣點數尚未確認。
- Tripo Studio 匯出的模型尺寸和 API 版不同，對頭部貼合的影響尚未實測。
- Hair Studio 的種子值、貼圖對齊、UV 匯出在 MCP 沒有對應參數，會用 Tripo 預設值。

### 驗證狀態

- 新增測試 `tests/app/mcp-providers.test.mjs`：12 個全過，全部使用假的 MCP 伺服器。
- `npm run test:public`：334 過、0 失敗、9 略過（搬到上游最新 `dev` 之後）。
- 完整 `npm test`：1662 過、186 失敗、18 略過。失敗來自這台 Mac 缺少私有角色套件，未修改的原版同樣失敗。
- `npm run packages:audit -- --source-only`、`npm run licenses:check`、`npm run build`：通過。
- 編輯器已在本機開啟並載入人物；設定已切到兩種 MCP，Flow 和 Tripo 都回報已登入。
- 實際呼叫（2026-12-21）：Flow MCP 經 Humanoit 的連線層生出一張 1:1 測試圖，33 秒、0 點；Tripo MCP 用 Humanoit 自己的登入取得上傳授權成功，測試在上傳前停止，沒有送出掃描。
- 登入換新（2026-12-21）：用實際存檔測過，過期的登入自動換新並寫回存檔，之後讀取任務成功。修正前同樣情況會直接失敗並顯示「Cannot reach Tripo MCP」。
- 匯入、重拓撲、綁骨骼（2026-12-21）：已用命令列工具對真的 Tripo 跑過。匯入兩次、綁骨骼兩次都成功；重拓撲任務成功但模型碎掉。低面數（`low-poly`）還沒有對真的 Tripo 跑過。
- 編輯器畫面（2026-12-21）：在 Hair → Generate 用 Flow MCP 生出髮型參考照，50 秒，Flow 點數沒有變動。
- 換衣服花紋（2026-12-22）：對真的 Flow 和 Tripo 跑過兩輪。第二輪用瘦高人物，T 恤依 Flow 參考圖換成扶桑花、短裙用文字改成黑色皮革，烘焙回 Humanoit 匯出的 GLB 後骨頭仍是 52 根。Tripo 共匯入 3 次、貼圖 3 次、匯出 3 次；Flow 4 張圖，各回報 0 點。
- 編輯器配對（2026-12-22）：用 `mcp/server.mjs` 配對成功，52 個工具可用；實際用過調身材、移除衣物、擷取畫面。自訂版型、匯入衣服、頭部貼合還沒試。
- 頭部掃描（2026-12-22）：Flow 產生正面和側面照，經 Humanoit 的頭部掃描接口走 Tripo MCP 取回頭部模型（110 秒），命令列工具貼合後載入編輯器，臉型確實改變。Tripo 多用 1 次多視圖生成；Flow 多 4 張圖（其中 1 次失敗重試）。
- **尚未驗證：** 在編輯器畫面裡從 New Human 生圖、從精靈畫面按鈕啟動頭部掃描，以及重建後的 Companion 安裝檔。

### 修改的檔案

- 新增：`services/mcp-providers.mjs`（兩種 MCP 的連線層）、`scripts/tripo-mcp.mjs`（Tripo 模型步驟的命令列工具）、`tests/app/mcp-providers.test.mjs`。
- 服務端：`services/api-keys.mjs`、`services/wizard.mjs`、`services/hair-studio.mjs`、`services/lips.mjs`、`companion/server.mjs`、`companion/build.mjs`。
- 畫面：`src/app/api-keys.js`、`src/app/settings/settings.css`、`src/wizard/Setup.jsx`、`src/app/i18n/zh-CN.json`。
- 文件：`docs/companion.md`、本資料夾（`docs/mcp-repro/`）。

