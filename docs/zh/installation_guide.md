# 安装指南

本文档介绍kpglibc的源码构建、RPM安装与卸载方法，涵盖已验证环境范围和安装后验证，适用于需要在鲲鹏服务器使用kpglibc的用户。

## 已验证环境

为保证您可以顺利安全地使用kpglibc，请确保所使用的环境信息在已验证环境范围内。

|操作系统|CPU类型|编译器|
|--|--|--|
|openEuler 22.03 LTS SP3|鲲鹏920系列处理器|GCC 10.3.1|
|openEuler 24.03 LTS SP2|鲲鹏950处理器|GCC 12.3.1|
|Debian 12|鲲鹏950处理器|GCC 12.2.0|

openEuler操作系统[openEuler下载页面](https://www.openeuler.openatom.cn/zh/download/?archive=true)。

>![](public_sys-resources/icon-notice.gif) **须知：** 
>
>- kpglibc目前只支持鲲鹏系列处理器，其他处理器使用kpglibc时会异常退出。如果以动态的方式加载kpglibc库，程序会在链接kpglibc时退出，造成未定义的结果。
>- kpglibc的time函数仅支持本指南所列的已验证操作系统环境。使用前请确认当前操作系统及版本在“已验证环境”表格范围内；不在范围内时请勿使用libkpglibc\_time.so。
>- kpglibc为底层原语库，计算流程涉及内存读写等操作。kpglibc不提供和发布操作系统，操作系统须用户自行安装，kpglibc不承担操作系统的安全责任，用户需要结合自身应用对操作系统安全加固，包括不安装或者剔除不必要的应用等。

## 安装

可选择从源码构建或[安装RPM包](#rpm打包安装)。

**编译安装步骤**

1. 获取kpglibc代码。

    ```bash
    git clone https://gitcode.com/boostkit/kpglibc.git
    ```

2. 编译kpglibc。

    ```bash
    cd kpglibc
    sh build.sh
    ```
    
    编译产物在`output`文件夹下。

**编译后验证**

执行**ll output**命令查看so，回显如下结果说明编译成功。

```output
lrwxrwxrwx 1 root root    24 Mar  5 11:27 libkpglibc_neon.so -> libkpglibc_neon.so.1.0.3
-rwxr-xr-x 1 root root 67376 Mar  5 11:27 libkpglibc_neon.so.1.0.3
lrwxrwxrwx 1 root root    27 Mar  5 11:27 libkpglibc_sve_950.so -> libkpglibc_sve_950.so.1.0.3
-rwxr-xr-x 1 root root 67376 Mar  5 11:27 libkpglibc_sve_950.so.1.0.3
lrwxrwxrwx 1 root root    23 Mar  5 11:27 libkpglibc_sve.so -> libkpglibc_sve.so.1.0.3
-rwxr-xr-x 1 root root 67376 Mar  5 11:27 libkpglibc_sve.so.1.0.3
lrwxrwxrwx 1 root root    24 Mar  5 11:27 libkpglibc_time.so -> libkpglibc_time.so.1.0.3
-rwxr-xr-x 1 root root 67376 Mar  5 11:27 libkpglibc_time.so.1.0.3
```

## RPM打包安装

KPGLIBC提供单个aarch64 RPM包，自动识别CPU并在安装时选择优化库。鲲鹏920（CPU part `0xd01`）选择NEON库，鲲鹏920新型号（`0xd02`）选择SVE库，鲲鹏950（`0xd06`）选择SVE 950库。其他或无法识别的CPU不支持安装。

**构建RPM**

在aarch64构建机上准备`rpm-build`、CMake、GCC、G++、Make，以及提供`/usr/bin/xmllint`的`libxml2`。在KPGLIBC仓库根目录执行：

```bash
mkdir -p ~/rpmbuild/SOURCES
git archive --prefix=kpglibc-1.0.4/ HEAD -o ~/rpmbuild/SOURCES/kpglibc-1.0.4.tar.gz
rpmbuild -ba spec/kpglibc.spec
```

RPM生成在`~/rpmbuild/RPMS/aarch64/`。spec版本号与源码归档版本必须保持一致；发布新版本时同步更新命令中的`1.0.4`。

**安装和验证**

首次安装时，若目标目录中已有同名库或链接，RPM会停止安装。请先核对文件来源并备份。

```bash
sudo rpm -Uvh ~/rpmbuild/RPMS/aarch64/kpglibc-1.0.4-1.aarch64.rpm
ls -l /usr/local/kpglibc/lib/
readlink -e /usr/local/kpglibc/lib/libkpglibc.so
rpm -V kpglibc
```

库安装在`/usr/local/kpglibc/lib`。程序可通过预加载通用链接启用CPU对应的优化库：

```bash
LD_LIBRARY_PATH=/usr/local/kpglibc/lib LD_PRELOAD=/usr/local/kpglibc/lib/libkpglibc.so ./your-program
```

RPM只保留当前机型的优化库和指向该文件的`libkpglibc.so`。仅当处理器与`/etc/os-release`中的系统版本匹配[已验证环境](#已验证环境)时，才额外保留时间函数库及其链接。openEuler必须精确匹配SP版本。例如鲲鹏920系列在22.03 LTS SP2上只安装字符串和内存优化库，在SP3上还会安装时间函数库。系统信息缺失时跳过时间函数库。升级前请检查应用的预加载配置。详见[打包说明](../../spec/README.md)。

## 卸载

通过RPM安装时，执行以下命令卸载。

```bash
sudo rpm -e kpglibc
```

如仅需删除源码目录，可在其父目录执行rm命令。

```bash
rm -rf ./kpglibc
```

## 修订记录

| 文档版本|发布日期 | 修改说明 |
| ------| -------|---------|
| 01| 2026-06-30 | 第一次正式发布。|
