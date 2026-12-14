# KPGLIBC RPM 打包与使用

一个 aarch64 RPM 适用于三种鲲鹏处理器。安装或升级时，RPM 读取 `/proc/cpuinfo`，在 `/usr/local/kpglibc/lib` 中只保留当前机型的优化库，并将 `libkpglibc.so` 直接链接到该文件。字符串和内存优化库只按 CPU 型号选择，操作系统版本仅影响是否保留时间函数库。

## 安装后保留的库

| 处理器 | CPU implementer | CPU part | `libkpglibc.so` 的目标 | 额外保留时间函数库的系统 |
| --- | --- | --- | --- | --- |
| 鲲鹏 920 | `0x48` | `0xd01` | `libkpglibc_neon.so.1.0.4` | openEuler 22.03 LTS SP3 |
| 鲲鹏 920 新型号 | `0x48` | `0xd02` | `libkpglibc_sve.so.1.0.4` | openEuler 22.03 LTS SP3 |
| 鲲鹏 950 | `0x48` | `0xd06` | `libkpglibc_sve_950.so.1.0.4` | openEuler 24.03 LTS SP2、Debian 12 |

CPU 无法识别时，RPM 拒绝安装。系统信息来自 `/etc/os-release`。openEuler 同时匹配 `VERSION_ID` 和完整的 `VERSION`，例如 `22.03` 和 `22.03 (LTS-SP3)`。Debian 按 `VERSION_ID=12` 匹配。系统信息缺失或不匹配时，字符串和内存优化库仍可安装。

例如，鲲鹏 950 在 openEuler 24.03 LTS SP3 上安装后，目录中只有以下两项。

```text
libkpglibc.so -> libkpglibc_sve_950.so.1.0.4
libkpglibc_sve_950.so.1.0.4
```

符合表中条件时，目录中还会保留 `libkpglibc_time.so` 和 `libkpglibc_time.so.1.0.4`。如果目标环境不符合条件，请移除应用中对时间函数库的预加载配置。

## 构建 RPM

以 openEuler aarch64 构建机为例，安装 `rpm-build`、CMake、GCC、G++、Make 和提供 `/usr/bin/xmllint` 的 `libxml2`。在 kpglibc 仓库根目录执行以下命令。`git archive HEAD` 只打包已提交的内容，请先确认 spec 与 `dependence.xml` 中的版本一致。

```bash
version=$(rpmspec -q --srpm --qf '%{VERSION}' spec/kpglibc.spec)
mkdir -p ~/rpmbuild/SOURCES
git archive --prefix="kpglibc-$version/" -o "$HOME/rpmbuild/SOURCES/kpglibc-$version.tar.gz" HEAD
rpmbuild -ba spec/kpglibc.spec
```

## 安装、升级与检查

二进制 RPM 位于 `~/rpmbuild/RPMS/aarch64/`。发行号可能包含发行版后缀。在同一终端校验本次构建的 RPM。若在其他机器安装，请在安装机上将 `pkg` 设为实际的 RPM 文件路径，再执行最后一条校验命令。

```bash
release=$(rpmspec -q --srpm --qf '%{RELEASE}' spec/kpglibc.spec)
pkg="$HOME/rpmbuild/RPMS/aarch64/kpglibc-$version-$release.aarch64.rpm"
rpm -K "$pkg"
```

校验失败时请停止安装。首次安装时，RPM 会拒绝覆盖同名文件或链接。升级时，若通用链接指向已安装包以外的库，RPM 也会停止安装。请先核对并备份冲突文件。

```bash
sudo rpm -Uvh "$pkg"
ls -l /usr/local/kpglibc/lib/
readlink -e /usr/local/kpglibc/lib/libkpglibc.so
rpm -V kpglibc
```

`rpm -ql kpglibc` 列出包内所有候选文件。实际保留的库以安装目录为准。更换 CPU 或升级操作系统后，请先执行 `rpm -V kpglibc`。若选库与当前环境不符，请用 `sudo rpm -Uvh --replacepkgs <RPM 文件路径>` 重装并再次校验。

## 按需加载

使用通用链接为单个程序启用字符串和内存优化。

```bash
LD_PRELOAD=/usr/local/kpglibc/lib/libkpglibc.so ./your-program
```

仅在[已验证环境](../docs/zh/installation_guide.md#已验证环境)中且时间函数库存在时，才可单独加载时间函数库。

```bash
LD_PRELOAD=/usr/local/kpglibc/lib/libkpglibc_time.so ./your-program
```

## 卸载

```bash
sudo rpm -e kpglibc
```
