# Installation Guide

## Verified Environments

To use kpglibc smoothly and securely, ensure that your environment is one of the verified environments.

|OS|CPU|Compiler|
|--|--|--|
|openEuler 22.03 LTS SP3|Kunpeng 920 series|GCC 10.3.1|
|openEuler 24.03 LTS SP2|Kunpeng 950|GCC 12.3.1|
|Debian 12|Kunpeng 950|GCC 12.2.0|

Download a required openEuler version from [Download Center](https://www.openeuler.openatom.cn/en/download/?archive=true).

>![](public_sys-resources/icon-notice.gif) **NOTICE**
>
>- kpglibc supports only Kunpeng series processors and will exit abnormally for any other processors. If a program dynamically loads kpglibc, the program exits when kpglibc is linked and an undefined result will be generated.
>- The kpglibc time function supports only the verified operating system environments listed in this guide. Before use, confirm that the current operating system and version appear in the Verified Environments table; do not use **libkpglibc\_time.so** outside that scope.
>- kpglibc is a primitive library whose computing process involves memory read and write operations. kpglibc does not provide or release an OS, or take responsibility for the OS security. You need to install an OS by yourself and perform security hardening, such as installing only necessary applications or uninstalling unnecessary applications that have been installed.

## Installation

This guide covers building kpglibc from source, installing the RPM package, and verifying the installation.

**Compilation and Installation**

1. Obtain the kpglibc code.

    ```bash
    git clone https://gitcode.com/boostkit/kpglibc.git
    ```

2. Compile kpglibc.

    ```bash
    cd kpglibc
    bash build.sh
    ```
    
    The generated artifacts are located in the `output` directory.

**Verification After Compilation**

Run `ls -l output` to check the shared libraries. The following example shows the output for version 1.0.4.

```text
lrwxrwxrwx 1 root root    24 Mar  5 11:27 libkpglibc_neon.so -> libkpglibc_neon.so.1.0.4
-rwxr-xr-x 1 root root 67376 Mar  5 11:27 libkpglibc_neon.so.1.0.4
lrwxrwxrwx 1 root root    27 Mar  5 11:27 libkpglibc_sve_950.so -> libkpglibc_sve_950.so.1.0.4
-rwxr-xr-x 1 root root 67376 Mar  5 11:27 libkpglibc_sve_950.so.1.0.4
lrwxrwxrwx 1 root root    23 Mar  5 11:27 libkpglibc_sve.so -> libkpglibc_sve.so.1.0.4
-rwxr-xr-x 1 root root 67376 Mar  5 11:27 libkpglibc_sve.so.1.0.4
lrwxrwxrwx 1 root root    24 Mar  5 11:27 libkpglibc_time.so -> libkpglibc_time.so.1.0.4
-rwxr-xr-x 1 root root 67376 Mar  5 11:27 libkpglibc_time.so.1.0.4
```

## RPM Package (Optional)

kpglibc provides one aarch64 RPM that detects the CPU during installation and selects the matching optimized library. Kunpeng 920 (CPU part `0xd01`) uses the NEON library, Kunpeng 920 new model (`0xd02`) uses the SVE library, and Kunpeng 950 (`0xd06`) uses the SVE 950 library. Other or unrecognized CPUs are not supported.

**Obtain the RPM**

Get a revision of the [kpglibc repository](https://gitcode.com/boostkit/kpglibc) that includes the [`spec/` directory](../../spec/README.md). The following steps build the RPM in `~/rpmbuild/RPMS/aarch64/`.

This example uses an openEuler aarch64 build host. Install `rpm-build`, CMake, GCC, G++, Make, and `libxml2`, which provides `/usr/bin/xmllint`. Run the following commands from the kpglibc repository root. The archive includes only files committed to `HEAD`. Check that the versions in the spec file and `dependence.xml` match before building.

```bash
version=$(rpmspec -q --srpm --qf '%{VERSION}' spec/kpglibc.spec)
mkdir -p ~/rpmbuild/SOURCES
git archive --prefix="kpglibc-$version/" -o "$HOME/rpmbuild/SOURCES/kpglibc-$version.tar.gz" HEAD
rpmbuild -ba spec/kpglibc.spec
```

**Verify package integrity**

The release may include a distribution suffix. In the same terminal, verify the package you just built.

```bash
release=$(rpmspec -q --srpm --qf '%{RELEASE}' spec/kpglibc.spec)
pkg="$HOME/rpmbuild/RPMS/aarch64/kpglibc-$version-$release.aarch64.rpm"
rpm -K "$pkg"
```

If you install on a different host, set `pkg` to the path of the RPM on that host and run `rpm -K "$pkg"` there. Stop if the check fails.

**Install and verify**

The first installation stops if a file or link with the same name already exists. An upgrade stops if the generic link points to a library outside the installed package. Check the conflicting files and back them up before retrying.

```bash
sudo rpm -Uvh "$pkg"
ls -l /usr/local/kpglibc/lib/
readlink -e /usr/local/kpglibc/lib/libkpglibc.so
rpm -V kpglibc
```

Libraries are installed under `/usr/local/kpglibc/lib`. Preload the generic link to enable the CPU-matched optimized library.

```bash
LD_PRELOAD=/usr/local/kpglibc/lib/libkpglibc.so ./your-program
```

The RPM keeps the selected library and its direct link, `libkpglibc.so`. It also keeps the time library and its link only if the CPU and OS release in `/etc/os-release` match the [verified environments](#verified-environments). The openEuler service pack must match exactly. For example, Kunpeng 920 systems running 22.03 LTS SP2 get only the string and memory library, while SP3 also gets the time library. Missing OS information disables installation of the time library. Check any preload settings before upgrading. See the [packaging guide](../../spec/README.md).

## Uninstallation

- If you installed from source with `bash build.sh install`, run the following command from the source directory. If you only ran `bash build.sh`, use `bash build.sh clean` to remove the build output.

    ```bash
    sudo bash build.sh uninstall
    ```

- If you installed the RPM, run the following command.

    ```bash
    sudo rpm -e kpglibc
    ```
