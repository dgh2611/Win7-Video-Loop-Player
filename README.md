# Win7 多功能视频循环 / 定时播放器

面向 **Windows 7 64 位** 的轻量视频循环与定时播放软件，兼容 Win10 / Win11。
基于开源 **VideoLAN VLC 3.0** 的 `libvlc.dll`，通过 Python 标准库 `ctypes` 直接调用 Win32 API，**零第三方 Python 依赖**，可离线运行。

## 功能

- **多视频连续播放**：添加文件（多选）/ 递归添加文件夹，自动按列表顺序连续播放
- **5 种播放模式**：顺序连续（播完停止）、列表循环、单视频循环、随机连续、随机循环
- **定时播放**：
  - 定时开始（到点自动启动播放）
  - 定时停止（到点自动停止）
  - 本次播放总时长（分钟，0 = 不限）
  - 单视频限时（秒，播满即切下一个，0 = 播完整视频）
- **播放列表管理**：双击跳转、删除、上移/下移、清空、载入/保存列表
- **实用功能**：全屏、窗口置顶、托盘图标与右键菜单、音量/静音、进度拖动、开机自启、启动后最小化
- **配置持久化**：所有设置与列表自动保存到 `config.json`
- **快捷键**：`空格` 播放/暂停、`F11` 全屏、`Esc` 退出全屏、`← / →` 上/下一个

## 一键安装（拖到另一台 Win7 电脑上直接双击）

`一键安装_Win7播放器.exe`（约 103 MB，单文件自解压）包含播放器、便携 VLC 3.0.21、VC++/UCRT 运行库：
1. 拷到目标 Win7 SP1 x64 电脑，双击（如弹出 UAC 提示，点「是」）。
2. 自动完成：解压到 `%USERPROFILE%\Win7VideoPlayer` → 静默安装 VC++/UCRT 运行库 → 创建桌面快捷方式 `Win7 Video Loop Player` → 启动播放器。
3. 之后从桌面快捷方式打开即可；卸载只需删除 `%USERPROFILE%\Win7VideoPlayer` 文件夹和桌面快捷方式。

## 方案一：免安装 exe（推荐，Win7 上无需 Python / VLC / 联网）

- 已预构建的离线包 `Win7VideoLoopPlayer-EXE.zip`：解压后直接双击 `Win7VideoLoopPlayer.exe` 即可（同目录已含便携 VLC 3.0.21，无需 Python / VLC / 联网）。
- 或从本仓库自行构建：打开 **Actions** → `Build Win7 x64 exe` → 手动运行一次，下载构建产物 `Win7VideoLoopPlayer-portable`。

解压后目录结构：
```
Win7VideoLoopPlayer.exe
vlc\                 (便携版 VLC 3.0.21，含 libvlc.dll)
安装运行库.bat        (可选：仅当 exe 双击无反应时运行一次)
vc_redist.x64.exe     (微软 VC++ 2015-2022 x64 运行库)
```

**在另一台 Win7 64 位计算机上部署**
1. 整包拷贝 `Win7VideoLoopPlayer-EXE.zip` 到目标机（U 盘/网络均可），解压到任意目录（路径可含中文，**不要放在需要管理员权限的目录**如 `C:\Program Files`）。
2. 目标机需为 **Windows 7 SP1 x64**（VLC 3.0.21 的最低要求）；未装 SP1 先升级 SP1。
3. 双击 `Win7VideoLoopPlayer.exe`。若双击无任何反应，右键「以管理员身份运行」`安装运行库.bat`（补齐 UCRT / VC++ 运行库，仅需一次），然后再双击 exe。
4. 全部依赖均为相对路径，不写系统目录、不依赖网络；只有勾选「开机自动运行」时才会写当前用户的注册表 Run 项。

> 程序按以下顺序查找 VLC：环境变量 `VLC_DIR` → 程序目录 `vlc\` → `C:\Program Files\VideoLAN\VLC` → `C:\Program Files (x86)\VideoLAN\VLC`。

## 方案二：源码运行（Win7 64 位，无需手动安装 Python）

1. 下载本仓库全部文件到同一目录，双击 **`启动播放器.bat`**。
   启动器会优先使用目录内的便携 Python（`python38\`，约 17MB）；若不存在会自动下载解压，无需安装 Python、无需配置 PATH。离线完整包已内置 `python38\` 与 `vlc\`，双击即用。
2. 安装 **VLC 3.0.21 (64-bit)**（最后一批支持 Win7 的版本），任选其一：
   - **免安装（推荐）**：双击 **`获取便携VLC.bat`**，自动下载便携版 VLC 3.0.21 到程序目录 `vlc\`（约 75MB，需联网一次，之后可离线使用）
   - 或手动下载安装版：https://www.videolan.org/vlc/releases/3.0.21.html
3. 若机器已装 Python 3.8.10，启动器也会自动识别。

## 使用步骤

1. 点击「添加文件」或「添加文件夹」导入视频（支持 MP4 / AVI / MKV / WMV / MOV / FLV / TS / RMVB / MPG 等 VLC 可解码格式）。
2. 在「播放模式」选择循环方式，点击「播放 / 暂停」开始。
3. 需要定时：勾选「定时开始」或「定时停止」，按 `YYYY-MM-DD HH:MM:SS` 填写时间（如 `2026-12-31 20:00:00`）；也可设置「本次播放时长」或「单视频限时」。
4. 关闭窗口时自动保存配置，下次打开沿用。

## 常见问题

| 问题 | 处理 |
| --- | --- |
| exe 双击无反应 | 右键管理员运行 `安装运行库.bat` 装 VC++/UCRT 一次；确认系统为 Win7 SP1 x64 |
| 提示 `Python 3.8 not found` | 联网运行一次 `启动播放器.bat` 自动下载便携 Python；或直接用离线完整包（已内置 `python38\`） |
| 提示缺少 `libvlc.dll` | 双击 `获取便携VLC.bat` 安装便携版，或安装 VLC 3.0.21，或把 VLC 目录设为环境变量 `VLC_DIR`，或使用方案一的便携版 |
| 中文路径无法播放 | 请确保 VLC 为 3.0.x（libvlc 3.0 支持 UTF-8 路径） |
| 某个格式无法解码 | 安装含完整解码器的 VLC 3.0.21 完整版 |
| 窗口最小化后继续播放 | 正常行为；托盘图标可右键控制或退出 |
| 开机自启失效 | 勾选「开机自动运行」会写入当前用户的注册表 Run 项，需保持 `player.py` / exe 路径不变 |

## 技术说明

- 语言：Python 3.8+ 标准库（`ctypes` / Win32 API），无需 pip 安装任何包
- 播放内核：VideoLAN libvlc 3.0.x（LGPL），通过 `libvlc_media_player_set_hwnd` 将视频嵌入原生窗口
- 构建：GitHub Actions 使用 Python 3.8.10 + PyInstaller 5.13.2 生成 Win7 SP1 x64 兼容 exe，并附带便携版 VLC
