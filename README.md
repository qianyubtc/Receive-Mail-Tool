<div align="center">

<img src="docs/images/mailtool-mark.svg" width="76" height="76" alt="收码台图标" />

# Receive Mail Tool

### 收码台 · 多邮箱验证码工作台

支持 Hotmail / Outlook、Gmail、QQ、163 和自定义 IMAP 邮箱。<br />
桌面版按批收信。服务器版提供 Web 管理台、单邮箱监听和 Webhook 回调。

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-5b8b49.svg)](https://www.python.org/downloads/)
[![Graph / IMAP](https://img.shields.io/badge/Mail-Graph%20%2F%20IMAP-397061.svg)](#邮箱授权)
[![桌面与服务器部署](https://img.shields.io/badge/Deployment-Desktop%20%2F%20Server-546859.svg)](#快速开始)
[![MIT License](https://img.shields.io/badge/License-MIT-44785d.svg)](LICENSE)

[**下载 Windows x64 免安装版**](https://github.com/qianyubtc/Receive-Mail-Tool/releases/download/v2026.11.07/Receive-Mail-Tool-Windows-x64.zip) · [**下载服务器版**](https://github.com/qianyubtc/Receive-Mail-Tool/releases/download/server-v2026.11.07/Receive-Mail-Tool-Server.zip)

[功能介绍](#功能介绍) · [快速开始](#快速开始) · [邮箱授权](#邮箱授权) · [常见问题](#常见问题) · [构建与验证](#构建与验证)

</div>

<p align="center">
  <img src="docs/images/desktop-preview.jpg" width="78%" alt="桌面工作台。左侧为邮箱列表，右侧为验证码和收信设置" />&nbsp;<img src="docs/images/mobile-preview.jpg" width="19%" alt="H5 竖屏工作台。顶部为验证码，中间为邮箱列表，底部为操作区" />
</p>

<p align="center"><sub>桌面与 H5 预览。图中的邮箱、邮件和验证码均为模拟数据。</sub></p>

## 功能介绍

| 功能 | 说明 |
| --- | --- |
| 批量导入 | 从 TXT 或剪贴板导入邮箱，自动编号，支持按编号或地址搜索。 |
| 多服务商 | 微软邮箱使用 OAuth。Gmail、QQ、163 和自建邮箱通过 TLS IMAP 收信，可混合分批监听。 |
| 分批监听 | 每批最多 20 个邮箱。完成一批后标记为已用，并选中下一批未用邮箱。 |
| 验证码提取 | 检查收件箱和垃圾箱，按邮件送达时间显示本批最新一条验证码。可打开邮件正文核对。 |
| 一键复制 | 复制邮箱地址或验证码。列表会高亮最近复制的邮箱。 |
| 本地管理 | 查看单个邮箱的近期邮件，按使用状态筛选，从回收站恢复或彻底移除本地记录。 |

## 快速开始

多服务商接入使用当前仓库源码，桌面版与服务器版均已提供导入入口。`2026.11.07` 发行包提供 Hotmail / Outlook 收码功能。

### Windows 免安装版

下载 [Windows x64 免安装包](https://github.com/qianyubtc/Receive-Mail-Tool/releases/download/v2026.11.07/Receive-Mail-Tool-Windows-x64.zip)，完整解压后双击 `MailCode/启动收码工具.bat`。适用于 Windows 10 / 11 x64，已内置 Python。

### 服务器版部署

下载 [服务器版部署包](https://github.com/qianyubtc/Receive-Mail-Tool/releases/download/server-v2026.11.07/Receive-Mail-Tool-Server.zip) 并在服务器上解压。需要 Python 3.9 或更高版本，推荐 Python 3.14，以便使用 IMAP IDLE。

1. 分别生成两个独立的随机令牌。运行以下命令两次。

   ```sh
   python3 -c 'import secrets; print(secrets.token_urlsafe(32))'
   ```

2. 在解压目录配置令牌并启动。将示例值替换为上一步生成的令牌。

   ```sh
   export MAILTOOL_API_TOKEN='YOUR_RANDOM_API_TOKEN'
   export MAILTOOL_ADMIN_TOKEN='YOUR_RANDOM_ADMIN_TOKEN'
   python3 mailtool_server.py serve
   ```

3. 同机打开 `http://127.0.0.1:8770/admin`，用管理令牌登录，导入邮箱 TXT。可以在网页手动收码，也可以在「收信设置」中配置业务 API 的 Webhook 回调。跨机器访问时，通过 HTTPS 反向代理转发到本机端口。

网页和 API 共用一个当前监听任务。提交新邮箱会替换上一个任务。[完整部署与接口说明](SERVER.md)

### 从源码运行桌面版

安装 [Python 3.9 或更高版本](https://www.python.org/downloads/)。程序只使用 Python 标准库。可以从仓库的 **Code → Download ZIP** 下载并解压源码，也可以克隆仓库。

```sh
git clone https://github.com/qianyubtc/Receive-Mail-Tool.git
cd Receive-Mail-Tool
```

| 平台 | 启动 |
| --- | --- |
| Windows | 双击 `启动收码工具.bat`，或运行 `py -3 mailtool.py --open`。也可以[构建内置 Python 的免安装包](#构建与验证)。 |
| macOS / Linux | 运行 `python3 mailtool.py --open`。macOS 也可双击 `启动收码工具.command`。 |

页面默认打开在 [127.0.0.1:8765](http://127.0.0.1:8765)。保留终端窗口即可在后台收信。端口被占用时，可以在启动命令末尾加 `--port 8766`。

### 查收第一批验证码

1. 点击 **导入邮箱**，粘贴账号信息或选择 TXT 文件。一行对应一个邮箱。
2. 在列表勾选本批邮箱，点击 **开始监听**。默认自动选择协议，Graph / IMAP 选项用于微软邮箱，其他邮箱始终使用自己的 IMAP 配置。
3. 在 **本批最新验证码** 查看结果。点击 **复制验证码**，或打开 **邮件详情** 核对原文。
4. 点击 **完成本批 → 下一批**，标记本批已用并选择下一批。如果监听正在运行，工具会接着监听下一批。

## 邮箱授权

在导入窗口选择邮箱类型，每次可批量导入同一服务商的邮箱。不同服务商可在同一个邮箱列表里使用。

| 邮箱类型 | 收信服务器 | 导入凭据 |
| --- | --- | --- |
| Hotmail / Outlook | Microsoft Graph 或 `outlook.office365.com:993` | OAuth `client_id` 与 `refresh_token` |
| Gmail | `imap.gmail.com:993`，SSL/TLS | Google 应用专用密码 |
| QQ 邮箱 | `imap.qq.com:993`，SSL/TLS | 开启 IMAP 后生成的邮箱授权码 |
| 163 邮箱 | `imap.163.com:993`，SSL/TLS | 开启 IMAP 后生成的客户端授权码 |
| 自建 / 其他 IMAP | 在导入窗口填写服务器、端口和 SSL/TLS 或 STARTTLS | 邮箱密码、应用专用密码或服务商授权码，可指定登录用户名 |

### Gmail、QQ、163 和自建邮箱

每行使用两段格式。

```text
demo@example.com----YOUR_APP_PASSWORD_OR_AUTHORIZATION_CODE
```

自建邮箱登录用户名与邮件地址不同时，可增加第三段。

```text
demo@example.com----YOUR_MAIL_PASSWORD----YOUR_LOGIN_USERNAME
```

Gmail 使用启用两步验证后生成的应用专用密码。是否可生成应用专用密码取决于账号与组织策略。服务器参数与授权准备可参考 Google 官方说明。[Google 应用专用密码](https://support.google.com/accounts/answer/185833)、[Gmail IMAP 参数](https://developers.google.com/workspace/gmail/imap/imap-smtp)

QQ 和 163 需在邮箱设置中开启 IMAP，并生成用于第三方客户端的授权码。163 连接会发送 IMAP ID 以标识客户端。[QQ 邮箱帮助](https://service.mail.qq.com/)、[网易邮箱帮助](https://help.mail.163.com/)

自建邮箱可使用 SSL/TLS（通常为 993）或 STARTTLS（通常为 143），端口可调整。连接会验证服务器证书。授权码和 IMAP 登录密码保存在本地数据库，列表接口仅返回邮箱信息。

### Hotmail / Outlook

导入时需要配对的 OAuth 应用 `client_id` 和邮箱 `refresh_token`。四段之间使用 `----` 分隔。

```text
demo@example.com----unused----YOUR_CLIENT_ID----YOUR_REFRESH_TOKEN
```

第二段是兼容字段，可以留空。程序使用 OAuth 查收邮件，密码字段在导入后丢弃。示例值仅作占位。

| 协议 | 授权要求 |
| --- | --- |
| Microsoft Graph | 默认协议。应用需要允许读取邮件正文的委派权限，例如 `Mail.Read`。参见 [Microsoft Graph 邮件权限](https://learn.microsoft.com/en-us/graph/api/user-list-messages?view=graph-rest-1.0#permissions)。 |
| IMAP | 邮箱需启用 IMAP，并授权 Outlook 的 `IMAP.AccessAsUser.All`。参见 [Microsoft IMAP OAuth 指南](https://learn.microsoft.com/en-us/exchange/client-developer/legacy-protocols/how-to-authenticate-an-imap-pop-smtp-application-by-using-oauth)。 |

申请刷新令牌时应包含 `offline_access`。授权失效后，重新获取令牌并导入同一个邮箱即可更新凭据。

## 常见问题

| 情况 | 处理 |
| --- | --- |
| 查收有延迟 | 在 **收信设置** 将默认 10 秒改为 5 秒，再点击 **重启本批**。间隔按每个邮箱完成查询后计算，网络、队列和微软限流都会影响实际耗时。 |
| 邮件在监听前已收到 | 在 **收信设置** 勾选 **显示监听前 10 分钟的邮件**，或从邮箱详情查看近期邮件。 |
| 邮件已到，验证码没显示 | 打开邮箱详情核对正文。自动识别覆盖常见数字和字母数字格式，部分格式需要人工核对。 |
| 切换标签页后还会查收吗 | 会。监听由本机后台服务执行，直到点击 **停止** 或关闭服务。 |

浏览器会记住上次成功启动监听时选择的协议和间隔。微软返回限流指令时，程序会按服务端要求推迟重试。

## 本机数据

网页默认仅允许本机访问，收信请求直接发送给对应邮箱服务商。程序以只读方式查收，邮箱管理操作只影响本地数据。

账号、刷新令牌、IMAP 登录凭据、邮件缓存和邮箱状态保存在 `.mailtool/accounts.sqlite3`。数据库未加密，请勿上传或分享 `.mailtool`。升级时先关闭工具，再将旧版的 `.mailtool` 复制到新版程序目录。已有数据库会自动添加多服务商字段，旧邮箱按微软 OAuth 配置继续读取。

<details>
<summary>Windows 局域网只读诊断</summary>

通过 `启动局域网诊断.bat` 可临时开启诊断服务。默认端口为 8767，读取日志需要启动时生成的访问码。日志记录操作阶段、耗时和错误类别，排除邮箱地址、令牌、验证码和邮件内容。

</details>

## 构建与验证

### Windows 免安装包

```sh
python3 scripts/build_windows.py
```

Windows 上可将 `python3` 替换为 `py -3`。构建脚本会下载 Python 官方 Windows x64 嵌入式运行时，验证 SHA-256 后生成 `dist/收码台-Windows-简洁版-x64.zip`。在 Windows 10 / 11 x64 上完整解压后，双击 `启动收码工具.bat` 即可使用内置 Python。详见 [Windows 使用说明](Windows使用说明.txt)。

### 开发检查

```sh
python3 -m unittest discover -s tests -v
node --check web/app.js
```

Python 测试使用模拟邮箱和临时数据库，覆盖验证码提取、批次切换、令牌刷新和诊断脱敏。Node.js 用于检查前端脚本语法。

## 项目缘起

芊羽最初从小布微软邮箱批发购买了一批 Hotmail 邮箱。收码台就是为集中查收这批邮箱的验证码而做的，最早的导入格式也来自该服务商的四段式账号信息。[查看 Hotmail 商品页](https://wuemail.cn/item/120)

## 许可证

项目源码采用 [MIT 许可证](LICENSE)。Windows 免安装包内的 Python 运行时许可见 `runtime/LICENSE.txt`。
