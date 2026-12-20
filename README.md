# CM12.1-x86-Emulator

CyanogenMod 12.1 (`cm_generic_x86`, Android 5.1.1 / API 22, x86) 系统镜像，修复并固化后可直接在现代 Android Emulator（QEMU2 / ranchu / goldfish AVD）中启动。

A CyanogenMod 12.1 x86 system image, patched and baked for the modern Android Emulator. No overlay (`system.img.qcow2`) or `-writable-system` is required after baking.

| 桌面（Trebuchet） | 首次设置（SetupWizard） |
| --- | --- |
| ![桌面](screenshots/home.png) | ![首次设置](screenshots/setup-wizard.png) |

## 状态

| 检查项 | 结果 |
| --- | --- |
| 系统版本 | `12.1-20261219-UNOFFICIAL-generic_x86` |
| Android | 5.1.1（API 22，userdebug） |
| `sys.boot_completed` | `1` |
| SetupWizard / Trebuchet | 正常启动，桌面可用 |
| `appwidget` 服务 | 已注册，无 AppWidget NPE |
| 图形渲染 | stock EGL + SwiftShader，正常渲染 |
| 文件管理器 | 创建 SD 卡后正常启动 |
| 相机 | 创建 SD 卡后可正常打开并显示预览 |
| 固化启动 | 不带 `-writable-system` 启动成功，无 `system.img.qcow2` |

> **缺陷声明：无基带（不支持通话、短信、移动数据），且存在音乐等未修复问题。仅供测试/怀旧/开发使用，详见下方“已知缺陷与限制”。**

## 已知缺陷与限制

| 项目 | 状态与说明 |
| --- | --- |
| 基带 / 通话 / 短信 / 移动数据 | **无基带**（系统显示“未知”），相关功能不可用 |
| 音乐（Eleven） | 曾崩溃循环，当前默认禁用，未修复 |
| 音频 | 本次验证使用 `-no-audio`，未验证扬声器、麦克风或耳机 |
| 真实硬件功能 | 无真实摄像头、GPS、传感器、蓝牙、NFC、指纹、SIM 等；模拟器虚拟设备未逐项验证 |
| 网络 / Wi-Fi | 未完成系统级验证 |
| GApps | 不包含 Google 服务或 Play 商店 |
| 性能 / 图形 | SwiftShader 软件渲染；仅验证基础界面，未测试游戏、3D 或视频播放 |
| 安全 / 稳定性 | Android 5.1.1 已停止安全更新；userdebug + test-keys，可能不稳定，勿暴露在公网 |
| 验证范围 | 仅验证首次启动、SetupWizard、Trebuchet/桌面、设置、文件管理器、AppWidget、相机预览；其他 CM 功能未完整测试 |

## 修复了什么

- **黑屏 / EGL 不匹配**：从官方 API 22 `default;x86` 系统镜像提取 stock EGL/GLES emulation、`libOpenglSystemCommon.so`、`libGLESv1_enc.so`、`libGLESv2_enc.so`、`lib_renderControl_enc.so` 及 ranchu HAL，替换 CM 旧库并补齐 ranchu 符号链接。
- **Trebuchet 崩溃**：补入 `/system/etc/permissions/handheld_core_hardware.xml`，修复 `AppWidgetService` 未注册导致的 `IAppWidgetService.deleteHost` NPE。
- **文件管理器 / 外部存储崩溃**：AVD 缺 `sdcard.img` 时 `/storage/sdcard` 未挂载，应用在 `ContextImpl.getExternalFilesDir()` 抛 `ArrayIndexOutOfBoundsException`。脚本会生成 512 MiB SD 卡镜像；补齐后文件管理器和相机均可正常打开。
- **ramdisk**：`boot/ramdisk-cm-patched.img` 补上 CM 的 `SYSTEMSERVERCLASSPATH`。
- **overlay 固化**：把 `system.img.qcow2` 合并回 raw `system.img`，不再依赖可写 overlay。

## 下载

预构建的 750 MiB `system.img` 放在本仓库 **Releases** 中（不把 750 MB 镜像直接提交到 Git）。

| 文件 | 大小 | SHA-256 |
| --- | ---: | --- |
| `system.img` | `786432000` 字节 | `9081c39ba9128cc864d4702722dd3975130d81437a6db92a4716ad8355741b39` |

仓库中的 `boot/ramdisk-cm-patched.img`（`1117240` 字节，SHA-256 `614a8cff4815e965d9cd1e9b984c556a36327d4f1a469e53aece183a5d496994`）是启动所必需的补丁 ramdisk。

## 环境要求

- Android SDK Emulator（Windows 下使用新版 `emulator\emulator.exe`，不要用旧 `tools` 里的 shim）
- Android SDK Platform-Tools（`adb`）
- SDK 中安装 `Android 5.1.1 (API 22) / default / x86` 系统镜像（启动内核/配置，以及提取 stock 库的来源）
- Windows PowerShell 7+（`scripts/40_run_emulator.ps1`）
- Python 3.10+，依赖见 `requirements.txt`

```powershell
pip install -r requirements.txt
```

> 需要先准备一个 API 22 x86 的 AVD（下面以 `cm12` 为例）。本仓库不包含 CM12.1 的源码构建产物；如果自行生成，请先有 CM12.1 `cm_generic_x86` 的 `system.img`。

## 快速开始（使用 Releases 的镜像）

### 1. 创建 AVD 并放入镜像

1. 用 Android SDK / AVD Manager 创建一个 API 22、x86 的 AVD，例如 `cm12`。
2. 把 Releases 中的 `system.img` 放到 AVD 目录：

   ```text
   <avd-home>\cm12.avd\system.img
   ```

3. 检查 `<avd-home>\cm12.avd\config.ini` 至少包含/修改为：

   ```ini
   disk.systemPartition.size=1024M
   hw.sdCard=yes
   sdcard.size=512M
   ```

4. 如果 AVD 中已经有旧的 `hardware-qemu.ini`，确认它的 `disk.systemPartition.initPath` 指向 `cm12.avd\system.img`；不确定时删除该文件，让模拟器重新生成。

> 注意区分：SDK 的 `system-images\android-22\default\x86\system.img` 是 stock 镜像，不要拿它当 CM12.1 启动。模拟器应使用 AVD 目录里的 `system.img`。

### 2. 生成 SD 卡（必须）

```powershell
python scripts\30_make_sdcard.py --avd-dir "<avd-home>\cm12.avd" --size 512M --force
```

不创建 `sdcard.img` 时，文件管理器/依赖外部存储的应用会崩溃。

### 3. 启动

```powershell
$env:ANDROID_SDK_ROOT = '<sdk-root>'
$env:ANDROID_AVD_HOME  = '<avd-home>'
$env:ANDROID_USER_HOME = '<user-home>\.android'   # 可选

.\scripts\40_run_emulator.ps1 -Avd cm12
```

Linux/macOS 或手动启动等价命令：

```sh
$ANDROID_SDK_ROOT/emulator/emulator -avd cm12 \
  -ramdisk boot/ramdisk-cm-patched.img \
  -gpu swiftshader -no-snapshot -no-audio
```

首次启动若黑屏，先确认不是息屏或锁屏：

```sh
adb shell svc power stayon true
adb shell settings put system screen_off_timeout 2147483647
adb shell input keyevent 224
adb shell input swipe 500 1400 500 300 250
```

## 从零应用补丁并固化（自行重建）

需要：

- 一份 CM12.1 `cm_generic_x86` 原始 `system.img`（放到 AVD 目录）
- 一份官方 SDK API 22 `default;x86` 的 **stock** `system.img`（脚本从中提取 stock 库；请先备份原文件，例如另存为 `system-stock.img`）

```powershell
# 1. 从本机 SDK stock 镜像提取兼容库和权限 XML
python scripts\00_extract_stock.py `
  --stock-image "<sdk>\system-images\android-22\default\x86\system-stock.img" `
  --out work\stock

# 2. 用 -writable-system 启动 CM12.1
.\scripts\40_run_emulator.ps1 -Avd cm12 -AvdHome "<avd-home>" -SdkRoot "<sdk>" -WritableSystem

# 另开终端：等系统启动完成后推入补丁（会 root/remount/reboot）
python scripts\10_apply_fixes.py --stock-dir work\stock

# 3. 重启进入系统确认正常后，彻底关闭模拟器，再执行固化
python scripts\20_bake_system.py `
  --avd-dir "<avd-home>\cm12.avd" `
  --backup-dir "E:\temp\cm12-bak"

# 4. 校验（通常由上一步自动调用）
python scripts\50_verify_image.py "<avd-home>\cm12.avd\system.img" --sha256
```

第 3 步会把 `system.img.qcow2` 用 `qemu-img convert -O raw` 合并进 `system.img`，并把旧 overlay 改名为 `system.img.qcow2.bak`。之后不带 `-writable-system` 启动即可。

> 不要用 `qemu-img commit`：本项目的 raw backing 文件在 emulator 附带的 qemu-img 上会报 `Block format 'file' used by node '#block...' does not support reopening files`，所以改用 `convert`。

## 仓库结构

```text
CM12.1-x86-Emulator/
├─ README.md
├─ LICENSE
├─ requirements.txt
├─ boot/
│  └─ ramdisk-cm-patched.img     # 补丁 ramdisk（CM SYSTEMSERVERCLASSPATH）
├─ screenshots/
│  ├─ home.png
│  └─ setup-wizard.png
└─ scripts/
   ├─ 00_extract_stock.py       # 从本机 stock image 提取库/权限 XML
   ├─ 10_apply_fixes.py         # adb root/remount/push/symlink
   ├─ 20_bake_system.py         # overlay -> raw system.img
   ├─ 30_make_sdcard.py         # 创建 512M sdcard.img 并更新 config.ini
   ├─ 40_run_emulator.ps1       # 启动模拟器（PowerShell）
   └─ 50_verify_image.py        # ext4 镜像补丁校验
```

## 常见问题

- **启动后黑屏**：多为息屏/锁屏，先执行上面的 `svc power stayon true` 并上滑解锁；确认日志里没有 SurfaceFlinger/EGL 错误。
- **文件管理器一启动就退出**：检查 `/storage/sdcard` 是否挂载；运行 `scripts\30_make_sdcard.py` 后重启模拟器。
- **固化时 qemu-img 报错**：确认模拟器进程已彻底退出；使用 `20_bake_system.py`（内部是 `convert`，不是 `commit`）。
- **启动到了 stock 系统**：检查 `hardware-qemu.ini` 的 `disk.systemPartition.initPath`；删除该 ini 后重新启动。
- **GApps**：镜像不包含 Google Apps；本项目的目标只是让 CM12.1 在模拟器中运行。

## 相关项目

- [pc739/CM10.2](https://github.com/pc739/CM10.2)：目录结构参考；ARM CM10.2 到 QEMU/Android Emulator 的移植。
- [CyanogenMod/android_device_generic_emulatorx86](https://github.com/CyanogenMod/android_device_generic_emulatorx86)、[LineageOS/android_device_generic_emulatorx86](https://github.com/LineageOS/android_device_generic_emulatorx86)：官方模拟器设备树。
- [programminghoch10/lineage-emulator](https://github.com/programminghoch10/lineage-emulator)：现代 LineageOS 的 Android Studio 模拟器镜像。

## License / 第三方组件

- 本仓库**原创的脚本和文档**采用 [Apache-2.0](LICENSE)。
- `boot/ramdisk-cm-patched.img`、`system.img` 中的 CyanogenMod / AOSP / Android SDK 组件版权归各自权利人所有，按各自原有许可证和条款分发；本项目与 CyanogenMod、LineageOS、Google 无关联。
- 仓库本身不直接保存 stock 专有库，脚本从用户本机 Android SDK 中提取。Releases 中的 `system.img` 为兼容性修复后的构建产物，包含官方 SDK 镜像中的模拟器运行库；不含 GApps 或 Google 专有 APK。
- 相关商标归各自权利人所有。
