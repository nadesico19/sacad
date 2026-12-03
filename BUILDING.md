# Building Instructions

To make Sacad work properly with the desired version of AutoCAD, we need to
build a .NET Framework library named `SacadMgd.dll` with ObjectARX SDK.

This document assumes that the reader is familiar with .NET Framework, which
means the ability to use Visual Studio to build a library independently. In
addition, the instructions written here are all recommendations, not
requirements. To reference the standardized process of building ObjectARX
libraries, you should read the official guide released by Autodesk.

## Environment

I will keep the C# language features to version 6.0, so Visual Studio 2015
Community Edition will be enough to build this library.

First of all, create a Class Library project named `SacadMgd` in the Visual
studio. In my workspace, the target version of .NET Framework is set to v4.6.1.
Then, add the existing .cs source file under `/SacadMgd/` into the project by
link or copy.

Next, add the dependent libraries. There are two parts of libraries in the
dependency.

### Newtonsoft.Json

Just install this package from NuGet, the latest version 13.0.1 will be ok.

### ObjectARX

If you have the SDK from version 2010 to 2012, add `AcMgd.dll` and `AcDbMgd.dll`
to the dependencies of the project.

If you have the SDK version 2013 or later, another `AcCoreMgd.dll` should also
be added besides the two files listed above.

Do not forget unchecking `Copy Local` flag, in the property panel of these DLL
from ObjectARX SDK.

### Output Files

When built successfully, there will be only `SacadMgd.dll`
and `Newtonsoft.Json.dll` in the output folder.

## Deployment

The output files should be placed under `/sacad/dll/{version}` folder.[^1]

The `version` placeholder should be replaced with number from 2010 to the latest
version of AutoCAD.

A typical structure of directory after deployment will be:

```
sacad
└──dll
   ├─2010
   │ ├─Newtonsoft.Json.dll
   │ └─SacadMgd.dll
   │
   └─2013
     ├─Newtonsoft.Json.dll
     └─SacadMgd.dll
```

When Sacad search for the DLL, it walks backward from the version your code have
requested. So if you create a client instance for AutoCAD 2020, the search will
hit the DLL under `/sacad/dll/2013`.

Typically, due to the difference of dependencies between ObjectARX 2012 and
2013, you should at least build two version of this library, to cover all
AutoCAD versions from 2010 to the latest.

[^1]: There is a `dll_location` variable in `config.py`. By changing this 
variable at runtime, Sacad will load dll from other specified place.

## 浩辰 CAD 插件

浩辰 CAD 2019–2027 共用 C# 6 源码。用 `GstarCadYear` 指定目标年份，默认 2027。`GstarCadDir` 指向对应版本的 SDK DLL 所在目录。下面使用本机浩辰 CAD 2027 安装目录作为示例。

```powershell
dotnet build .\SacadMgd\GstarCAD\SacadMgd.GstarCAD.csproj -c Release -p:GstarCadYear=2027 "-p:GstarCadDir=D:\Program Files\浩辰软件\浩辰CAD2027"
```

| 浩辰版本 | 目标框架 | SDK 引用 |
| --- | --- | --- |
| 2019–2023 | .NET Framework 4.8 | `gmap.dll`、`gmdb.dll` |
| 2024–2025 | .NET Framework 4.8 | `GcCoreMgd.dll`、`GcDbMgd.dll`、`GcMgd.dll` |
| 2026–2027 | .NET 8 Windows x64 | `GcCoreMgd.dll`、`GcDbMgd.dll`、`GcMgd.dll` |

生成的 `SacadMgd.dll` 和 `Newtonsoft.Json.dll` 位于 `sacad/dll/gstarcad-<年份>/`。查找时优先使用对应年份，然后仅在 **2019–2023** 或 **2024–2025** 的同档范围内向低年版查找。2026 和 2027 各自需要对应年份的 DLL。

Python 分别通过 `sacad.Acad.get_available()` 和 `sacad.Acad.get_available_gstar()` 查询两种 CAD 的安装情况。连接浩辰时可使用 `sacad.instant_acad(acad_name=sacad.GSTAR_2027)`，或用 MCP 的 `cad_connect` 传入 `{"version":"GSTAR_2027"}`。`LATEST` 选择最新已安装的受支持 AutoCAD。

## 打包 MCP

从仓库根目录运行以下命令，生成 `.tmp/mcp/sacad-mcp-<版本>.zip`。

```powershell
.\mcp\runtime\python.exe -B .\mcp\package_mcp.py
```

- `mcp/runtime/` 使用首版 MCP 的完整便携运行时（Python 3.8.10 x64、NumPy 1.24.4、pywin32 305），由 Git 忽略。新检出时，把旧版 `sacad-mcp` 安装包中的 `runtime/` 放到这个位置即可。脚本依据 `mcp/runtime-lock.json` 校验关键运行时文件。
- 脚本从当前仓库的 `sacad/` 收录 Python 模块和现有 DLL。新检出时，按上文部署 DLL，使 `sacad/dll/2010/` 和 `sacad/dll/2013/` 各有一份 `SacadMgd.dll` 和 `Newtonsoft.Json.dll`。其他数字版本目录也按同样的文件对收录。
- 如果要发布给浩辰 CAD 用户，请先构建所需版本的插件。打包脚本会校验并收录 `sacad/dll/gstarcad-<年份>/` 中的 `SacadMgd.dll` 和 `Newtonsoft.Json.dll`。
- `mcp/sacad_mcp/__init__.py` 中的 `__version__` 同步用于 MCP 握手、ZIP 文件名、解压目录名和 `bundle-manifest.json`。发布新版本时在此处更新版本号。同名 ZIP 已存在时，脚本会报错。

打包使用现有 DLL，无需触发编译。解压后按包内的 `README.md` 和 `config/` 中的示例配置 Codex 或 WorkBuddy。
