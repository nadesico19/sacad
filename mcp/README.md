# sacad-mcp

基于现有 sacad 的 Windows 本地 MCP 服务，面向 Codex 和 WorkBuddy。纯 Python 3.8，使用随包运行时，不需要 Node.js、pip、FastAPI、MongoDB 或完整 pyteq 源码环境。

## 目录

```text
sacad-mcp-<版本>/
  runtime/          便携 Python 3.8.10 x64 和随附依赖
  sacad/            发布时从 sacad 仓库收录的 Python 模块和 DLL
  sacad_mcp/        MCP 协议、工具定义、CAD 执行线程、数据校验和知识检索
  docs/             给模型按需读取的 pyteq/sacad 绘图经验
  assets/           已有样式快照及通用模板示例
  config/           Codex / WorkBuddy 配置片段
  licenses/         sacad 和 Newtonsoft.Json 的许可证
  run_mcp.py        Python 入口
  start.cmd         便于手动指定为启动命令的包装器
  bundle-manifest.json  发布版本、文件清单及校验信息
```

解压后复制整个目录，并按实际安装位置填写配置文件中的绝对路径。`runtime/` 约 385 MiB。服务首次启动时会创建 `.tmp/`，用于 COM 缓存、临时文件和写操作日志。

## 接入

不要在交互终端双击后等待界面。stdio MCP 的正常行为是等待客户端发送协议消息。由客户端启动以下命令：

```text
<发布目录>\runtime\python.exe -B -u <发布目录>\run_mcp.py
```

将配置示例中 `command` 和 `args` 里的路径都替换为解压后的实际绝对路径。Codex 用户将 `config/codex.toml` 的表合并到 `~/.codex/config.toml`。WorkBuddy 用户将 `config/workbuddy.json` 的 `sacad` 项合并到 MCP 设置，或 `~/.workbuddy/mcp.json` 的 `mcpServers` 中。

单次工具等待默认 90 秒，可通过 `timeout_seconds` 设置 1–300 秒。Codex 示例把客户端超时设为 330 秒，让服务有机会先报告超时。WorkBuddy 若先超时，重新查询写操作状态。

## 建议的模型操作流程

1. `cad_search_docs` 搜索问题；`cad_read_doc` 读取相关经验。先看 `quickstart`、`styles-and-scale`。
2. `cad_list_assets` 查看标准样式，`cad_describe_type` 查看字段和枚举。
3. `cad_status` 查看支持的已安装 CAD 版本；`cad_connect` 显式连接。
4. 保存返回的 `document.document_token`。需要用户预选时，在连接完成后再选择对象。
5. 读取选择集、图形或组；用 `cad_result_page` 分页查看。
6. 每次写操作给一个新的唯一 `operation_id`，明确单位后提交批次。
7. 超时或取消后先查 `cad_operation_status`，不要换一个 ID 自动重试。
8. 完成后 `cad_disconnect`；它不关闭 CAD 或文档。

## 工具

| 工具 | 作用 |
| --- | --- |
| `cad_search_docs` / `cad_read_doc` | 检索与读取绘图知识库 |
| `cad_list_assets` | 查看内置样式和模板 |
| `cad_describe_type` | 列出 sacad 类型、字段、枚举 |
| `cad_status` / `cad_connect` / `cad_disconnect` | CAD 状态与连接管理 |
| `cad_read_selection` / `cad_read_drawing` / `cad_read_groups` | 读取选择、资源表或组 |
| `cad_result_page` | 有界读取缓存结果 |
| `cad_evaluate` | 计算候选实体的 CAD 几何属性，不插入图纸 |
| `cad_insert` | 批量插入实体、完整数据库或内置模板，可附加样式 |
| `cad_delete` | 删除明确的组或同一读取结果中的实体 |
| `cad_save_as` | 另存为不存在的 DWG 路径 |
| `cad_operation_status` | 查询写操作结果和不确定状态 |

MCP 同时提供 `sacad://docs/<doc_id>` 只读 Resources。文档目录不会自动进入模型上下文，所以也提供检索工具。检索使用本地词项与中文二元词组，无模型下载、云服务或额外费用。

## 行为边界

- 使用固定 STA 线程串行调用 sacad；同一 Windows 用户桌面会话通过命名互斥锁独占 CAD，Codex 与 WorkBuddy 轮流使用。
- 绑定当前活动文档并在操作前后检查 COM 身份。调用期间用户仍须避免切换活动图纸；现有 DLL 未提供原子文档绑定。
- `cad_status` 直接查注册表，分别用 `versions` 和 `gstar_versions` 返回已安装的 AutoCAD 和浩辰 CAD 版本。连接和文档信息取自快照，`connection_checked_at` 是最近一次更新连接状态或核对活动文档的 UTC 时间。文档名称和路径在连接或通过 `cad_save_as` 另存时更新。连接浩辰时给 `cad_connect` 传入 `GSTAR_2019` 至 `GSTAR_2027` 中的版本，包内需要有匹配的插件。`LATEST` 用于选择 AutoCAD。
- 首次连接会通过 NETLOAD 加载插件、设置 CAD 的 TRUSTEDPATHS，并可能清空预选集。客户端应连接后再选择。服务将 COM、NETLOAD 命令提交、TCP 握手等阶段的耗时写入 stderr。
- `units` 是对数值的明确声明，不自动换算、不修改 INSUNITS。原生角度字段为弧度，整体变换的 `rotation_degrees` 为度。
- 普通插入创建新实体；`upsert` 处理同名资源，不是通用实体原位更新。没有合并“插入＋删除”为单一原子事务。
- 已开始的 CAD 操作不能通过 MCP 取消可靠撤销。服务只取消尚未执行的排队请求；已开始的写操作继续记录结果。CAD 卡在交互提示时，用户在 CAD 中结束提示。
- `.tmp/operations.jsonl` 保留写操作回执；服务异常退出后未完成的写操作视为 `unknown`。不要清理不确定操作的日志后自动重试。可用同 ID、同参数读取完成回执；`timeout_seconds` 不影响幂等比对。
- `cad_delete` 在 CAD 确认提交删除事务后返回 `success`，并在操作日志中记为 `completed`。`num_deleted` 是插件返回的删除计数。
- 读取结果最多保留最近 4 个，每个原始 JSON 不超过 32 MiB。当前 DLL 先完整读取请求的数据，再由适配层分页；大图优先选择局部对象。
- 保存工具拒绝覆盖文件，不提供文件删除工具。CAD 实体删除是图形数据库操作，不是磁盘文件删除。
- 不开放任意 Python、AutoLISP、Shell 或 CAD 命令执行入口。仅接收已知 sacad 类型，拒绝外部 Jsonify 模块路径。

## 知识库维护

知识来自已读取的 pyteq 代码，来源和范围见各主题及 `docs/sources.json`。这是首版通用绘图经验整理，不声称涵盖整个既有代码库的所有工程算法。术语不明确的专业规则应先向维护者确认，不能根据名称猜测。

增加主题时新增 `docs/*.md` 并更新 `docs/index.json`。增加可发布资产时更新 `assets/index.json`。打包脚本按这两个索引收录文档和资产，并根据实际归档内容生成 `bundle-manifest.json`。

## 协议和来源

实现采用 MCP stdio 子集：初始化、版本协商、ping、工具列表/调用、只读资源及取消通知；不声明 HTTP、OAuth、prompts、订阅、sampling 或 tasks 能力。

- [MCP stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
- [MCP 生命周期](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
- [MCP 取消](https://modelcontextprotocol.io/specification/2025-11-25/basic/utilities/cancellation)
- [sacad 上游](https://github.com/nadesico19/sacad)
- [Codex MCP 配置](https://developers.openai.com/codex/mcp/)
- [WorkBuddy MCP 配置](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/MCP-Guide)
