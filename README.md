# 孕读陪伴 · 备忘微信提醒（GitHub Actions 云端版）

把「日程备忘到点提醒」跑在 GitHub 的服务器上，**手机/电脑关机、断网都不影响**。

- 每小时整点运行一次（GitHub 服务器可能延迟几分钟）。
- 推送内容：接下来 60 分钟内到点的备忘（标注还有几分钟）+ 刚过去 60 分钟内漏提醒的备忘。
- 已完成的备忘不推；同一条只推一次（去重记录在云端数据库，和本机任务共用）。
- 免费：公开仓库不限时长；**请建成 Private（私有）仓库**，私有仓库免费额度 2000 分钟/月，本任务每小时一次，每月约 720 分钟，够用。

## 一、在 GitHub 网页上建仓库（约 2 分钟）

1. 打开 https://github.com 登录（没有账号先注册）。
2. 右上角 **+ → New repository**：
   - Repository name 填 `peidu-remind`；
   - 选 **Private**；
   - 不要勾选 Add a README；
   - 点 **Create repository**。

## 二、创建两个文件

### 1）`remind.py`
在仓库页点 **Add file → Create new file**，文件名填 `remind.py`，把本文件夹里 `remind.py` 的内容全文粘贴进去，点右上角 **Commit changes → Commit changes**。

### 2）`.github/workflows/remind.yml`
再点 **Add file → Create new file**，文件名一栏直接输入：

```
.github/workflows/remind.yml
```

（输入斜杠会自动建目录），把本文件夹里 `.github/workflows/remind.yml` 的内容全文粘贴进去，**Commit changes**。

## 三、填入 Server酱 SendKey（Secret）

仓库页 **Settings → Secrets and variables → Actions → New repository secret**：

- Name：`SERVERCHAN_SENDKEY`
- Secret：你的 Server酱 SendKey（`SCT` 开头那串）
- 点 **Add secret**

> 可选：想换同步码时，在同页 **Variables** 里加一个 `PEIDU_CODE`，值为你的同步码；不加则用脚本内置的当前同步码。

## 四、启用并测试

1. 点仓库顶部 **Actions** 标签（首次可能要确认启用 workflows）。
2. 左侧点 **孕读陪伴 · 备忘微信提醒** → 右侧 **Run workflow**：
   - mode 选 `test`；
   - 点绿色 **Run workflow**。
3. 等约 20 秒刷新，运行记录变成绿色对勾，微信应收到「✅ 测试：孕读陪伴备忘提醒已连通」。
4. 再跑一次 mode 选 `run`，日志显示「无到点备忘」或「已推送…」即正常。

## 五、验证到点提醒

在孕读陪伴页面「阅读进度 → 当天日程」添加一条带时间的备忘（例如下一个整点之后的 20 分钟），页面保持打开一会儿让它同步到云端。到下一个整点，GitHub 会自动检查并推送，微信收到「⏰ HH:MM 备忘提醒（还有 N 分钟）」。

## 说明与维护

- **调度时间**：`remind.yml` 里 `cron: '0 * * * *'` 是每小时整点（UTC，与北京时间整点一致）。想更密可改 `*/30 * * * *`（每 30 分钟），但私有仓库免费额度会翻倍，建议保持每小时。
- **延迟**：GitHub 免费计划任务高峰期可能晚几分钟到十几分钟触发，属正常；提醒窗口是「到点前 60 分钟」，晚几分钟不会漏。
- **保活**：GitHub 会在仓库 60 天无活动后暂停计划任务；工作流内置了每月 1 日自动提交一次 `.keepalive`，无需你操作。
- **安全**：仓库务必保持 Private。SendKey 只存在仓库 Secret 里，不会出现在代码或日志中；`remind.py` 里含你的同步码与云服务公开访问键（只用于读你的备忘并去重）。
- **额度**：Server酱免费版每天 5 条；本任务每小时最多合并成 1 条，备忘多时可能超出，可到 Server酱控制台升级或改成早晚汇总。
- **停用**：不再需要时，在 Actions 里停用该 workflow，或删除仓库即可。
