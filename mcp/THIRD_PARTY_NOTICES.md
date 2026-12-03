# 第三方组件

`runtime/` 沿用首版 MCP 随附的 Python 3.8.10 嵌入式运行时。Python、NumPy、pywin32 和其他随附软件的许可、元数据和版权信息在各自目录中。Python 许可见 `runtime/LICENSE.txt`，其他包信息见 `runtime/Lib/site-packages/*.dist-info/`。

`sacad/` 的 Python 模块和 DLL 在发布时从 sacad 仓库收录。模块保留 Chin Ako 的版权和 Mulan PSL v2 声明。归档中的 `licenses/sacad-upstream-LICENSE.md` 来自仓库的 `LICENSE.md`。 [sacad 仓库](https://github.com/nadesico19/sacad) · [Mulan PSL v2](https://license.coscl.org.cn/MulanPSL2)

随包分发的 `Newtonsoft.Json.dll` 使用 MIT 许可，见 `licenses/Newtonsoft.Json-LICENSE.md`。

`assets/styles/` 是用户 pyteq 项目已有样式文件的副本；具体来源见 `assets/index.json`。它们不是新制定的通用工程制图标准。SHX 字体本身未加入此发布包，使用这些样式的 CAD 环境需要已有相应字体。

