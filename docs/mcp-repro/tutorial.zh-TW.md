# 操作教學：在 Humanoit 使用 Flow MCP 與 Tripo MCP

這份教學是 2026-12-21 在這台 Mac 上實際走一遍後寫下的紀錄。每個步驟後面的輸出和截圖都是當時的實際結果。

- **有實際執行的：** 開啟編輯器、設定頁、Flow MCP 生一張圖、Tripo MCP 的所有免費指令與「只列計畫」的試跑。
- **沒有執行的：** 會送出 Tripo 任務的步驟（匯入、重拓撲、低面數、綁骨骼、頭部掃描）。這些可能扣點，教學裡只寫指令，標為「未執行」。

## 1. 啟動編輯器

在專案資料夾執行：

```sh
HUMANOIT_PACKAGES_ROOT="$HOME/Humanoit/PrivateAssets/Companion/Packages" npm run dev:backend
```

然後用瀏覽器開 <http://127.0.0.1:5848/editor>。

- 開 `http://127.0.0.1:5848/` 會先看到專案清單，開 `/editor` 會直接進編輯器。
- 沒有設定 `HUMANOIT_PACKAGES_ROOT` 時，編輯器會顯示需要授權的角色套件。

**實際結果：** 編輯器載入 Petite 01，分頁標題是「Petite 01 · Humanoit Editor」。

## 2. 確認圖片來源是 Flow MCP

1. 按編輯器上方的 **Settings**。
2. 左側選 **Integrations → Nano Banana**。
3. **Connection** 選 **Flow MCP**，按 **Save**。


- 右上角的「Using Flow MCP」表示目前實際使用的來源。
- 下方那行字是 Flow MCP 的狀態。顯示「Flow MCP is installed」才能用。
- 要換回金鑰，把 Connection 改成 **API key** 再存檔，原本的金鑰欄位會出現。

## 3. 確認 3D 來源是 Tripo MCP

1. 同一個設定視窗，左側選 **Integrations → Tripo**。
2. **Connection** 選 **Tripo MCP**，按 **Save**。
3. 還沒登入時按 **Sign in to Tripo**，瀏覽器會開 Tripo 的授權頁，同意後回到這裡。


- 「Signed in」表示登入存檔可用。
- **Sign in again** 用在登入失效時，不需要先登出。
- **Sign out** 會刪掉這台電腦上的登入存檔。

**實際結果：** 兩頁都顯示使用 MCP，Tripo 顯示已登入，**Sign in again** 按鈕有出現。這次沒有按登入或登出。

## 4. 用 Flow MCP 生一張圖

Flow MCP 用它自己的 Chrome 視窗畫圖。開始前要確認那個視窗裡：

- 已經登入 Google。
- 已經開著一個 Flow 專案。

在編輯器裡，New Human 的生圖、Hair Studio 的髮型圖、嘴唇貼圖都會走這條路，操作方式和用金鑰時一樣。限制是每張圖最多 3 張參考圖。

**實際結果：** 這次直接對編輯器的生圖端點送出和 New Human 相同格式的請求，附一張自製的純色參考圖，要求「這個顏色的陶瓷花瓶」。

```text
OK 200 image/jpeg 1879002 bytes 109s
```


- 花了 109 秒，回傳一張 JPEG，顏色有照參考圖。
- Flow MCP 回報這個工作的點數是 0。
- **待確認：** Flow 顯示的剩餘點數在這段時間從 1050 變成 1043。Flow 對這張圖的報價是 0，Humanoit 也設了上限 0，所以無法判斷這 7 點是不是這張圖造成的，也可能是同一個帳號同時在別處使用。請在 Flow 的點數紀錄裡確認。
- 這次沒有從 New Human 的畫面一路點到生圖，那一段仍未驗證。

## 5. 用 Tripo MCP 處理模型（命令列）

編輯器裡沒有綁骨骼的按鈕，這些步驟在專案資料夾用命令列執行。帳號和登入與設定頁相同。

**規則：沒有加 `--yes` 的指令只會列出計畫，不會送出，也不會扣點。**

### 5.1 查任務狀態（免費）

```text
$ node scripts/tripo-mcp.mjs status <id>
Tripo task fail (task <id>, rig_model, ended 2026-12-21T09:09:52.755Z; Tripo gave no reason)
```

這是今天失敗的綁骨骼任務。Tripo 的紀錄沒有錯誤原因，所以顯示「Tripo gave no reason」。

### 5.2 數模型面數（免費，只讀本機檔案）

```text
$ node scripts/tripo-mcp.mjs faces ~/Documents/humanoit-test/petite-01-untextured.obj
This model has 488,196 faces. Tripo rigging has failed at about 488,000 faces and worked at about 88,000. Reduce it first: remesh an untextured model, or use smart low-poly on a textured one.
```

### 5.3 匯入模型（未執行）

```text
$ node scripts/tripo-mcp.mjs import ~/Documents/humanoit-test/petite-01-untextured.obj
This would submit to your Tripo Studio account and may use credits:
  - import ~/Documents/humanoit-test/petite-01-untextured.obj
Nothing was sent. Add --yes to submit.
```

加上 `--yes` 才會上傳並匯入。完成後會印出新的模型 id，後面的步驟用它。

### 5.4 降面

**還沒貼圖的模型用 `remesh`**，上限 5 萬面。對已貼圖的模型試跑，會先被擋下：

```text
$ node scripts/tripo-mcp.mjs remesh <id> --faces 50000
This would submit to your Tripo Studio account and may use credits:
  - remesh <id> to 50000 faces
This model is textured, and Tripo remeshes untextured models only. With --yes this command stops here. Reduce it with: node scripts/tripo-mcp.mjs low-poly <id>
Nothing was sent. Add --yes to submit.
```

面數超出範圍也會在送出前被擋下：

```text
$ node scripts/tripo-mcp.mjs remesh <id> --faces 90000
Tripo remesh accepts 500 to 50,000 faces.
```

**已貼圖的模型用 `low-poly`**，三角面上限 2 萬（未執行）：

```text
$ node scripts/tripo-mcp.mjs low-poly <id> --faces 20000
This would submit to your Tripo Studio account and may use credits:
  - smart low-poly <id> to 20000 faces
Nothing was sent. Add --yes to submit.
```

### 5.5 綁骨骼（未執行）

直接綁高面數模型時會提醒：

```text
$ node scripts/tripo-mcp.mjs rig <id>
This would submit to your Tripo Studio account and may use credits:
  - rig <id> (biped)
No reduction requested. Tripo rigging has failed on a model of about 488,000 faces. Use --remesh for an untextured model, or run low-poly first for a textured one.
Nothing was sent. Add --yes to submit.
```

要先降面再綁，加 `--remesh`。這只適用還沒貼圖的模型：

```text
$ node scripts/tripo-mcp.mjs rig <id> --remesh 50000
This would submit to your Tripo Studio account and may use credits:
  - remesh <id> to 50000 faces
  - rig the remeshed model (biped)
This model is textured, and Tripo remeshes untextured models only. With --yes this command stops here. Reduce it with: node scripts/tripo-mcp.mjs low-poly <id>
Nothing was sent. Add --yes to submit.
```

### 5.6 建議的完整順序

**還沒貼圖的高模：**

```sh
node scripts/tripo-mcp.mjs import <model.obj> --yes
node scripts/tripo-mcp.mjs rig <匯入後的模型 id> --remesh 50000 --yes
```

貼圖要在綁骨骼之前做，這個工具沒有貼圖步驟。

後來實際跑過：多部件的穿衣人物用 `--remesh` 會碎掉，要先在本機降面再匯入。見 [流程紀錄](mcp-character-workflow.zh-TW.md)。

**已經貼圖的模型：**

```sh
node scripts/tripo-mcp.mjs low-poly <模型 id> --faces 20000 --yes
node scripts/tripo-mcp.mjs rig <低面數後的模型 id> --yes
```

- 每個步驟會每 15 秒回報一次進度，完成後印出新的模型 id。
- 同一個指令重複執行會找回第一次的任務，不會重送。要真的重送才加 `--new`。
- 失敗時會印出任務狀態、任務 id、類型和結束時間。

## 6. 登入過期時

Tripo 的登入每 15 分鐘到期，Humanoit 會自動換新並寫回存檔，平常不需要處理。

看到「Choose Sign in again in Settings → Tripo」時，到設定頁按 **Sign in again**。舊的登入存檔不會被清掉。

**實際結果：** 這次執行免費指令時，存檔的修改時間更新到 19:37，表示過期的登入有自動換新並寫回，檔案權限維持只有本人可讀寫。

## 7. 切換中文介面

**Settings → General → Editor → Language** 選 **简体中文**，按 **Save**。目前只有簡體中文，沒有繁體中文。這次沒有切換，避免改到你瀏覽器裡的設定。

## 這次走一遍發現並修正的問題

1. **超出範圍的面數在試跑時沒有被擋下。** `remesh --faces 90000` 原本會照樣列出計畫，要到加了 `--yes` 才報錯。現在試跑就會報「Tripo remesh accepts 500 to 50,000 faces」。不認得的骨架類型和不支援的檔案格式也一樣提前報錯。
2. **對已貼圖的模型重拓撲沒有任何提醒。** 這正是今天那個模型的情況。現在指令會先免費查詢模型的來源：已貼圖時，試跑會提醒改用 `low-poly`，加了 `--yes` 也會直接停下，不送出。

兩項都加了測試，`tests/app/mcp-providers.test.mjs` 12 個全過。

## 還沒驗證的部分

- 匯入、重拓撲、低面數、綁骨骼對真的 Tripo 送出後的結果。
- 降面之後綁骨骼是否就會成功。
- 從 New Human 畫面操作的完整生圖與頭部掃描。
- 「已貼圖」的判斷只在今天這一個模型上對過 Tripo 的實際回應。
