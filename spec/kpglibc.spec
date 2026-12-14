%global debug_package %{nil}
%global kpglibc_libdir /usr/local/kpglibc/lib
%global kpglibc_variants neon sve sve_950
# A single host only provides a subset of the libraries in the payload.
%global __provides_exclude_from ^%{kpglibc_libdir}/
# libsymlink can turn the time symlink into a dependency on our private SONAME.
%global __requires_exclude_from ^%{kpglibc_libdir}/libkpglibc_time[.]so$

Name:           kpglibc
Version:        1.0.4
Release:        1%{?dist}
Summary:        Optimized glibc routines for Kunpeng processors
License:        LGPL-2.1-or-later AND Apache-2.0 AND (MIT OR Apache-2.0 WITH LLVM-exception)
URL:            https://gitcode.com/boostkit/kpglibc
Source0:        %{name}-%{version}.tar.gz
ExclusiveArch:  aarch64
BuildRequires:  cmake
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  /usr/bin/xmllint
Requires(pre):  /usr/bin/awk /usr/bin/readlink /usr/bin/rpm
Requires(post): /usr/bin/awk /usr/bin/readlink /usr/bin/ln /usr/bin/rm /usr/bin/rpm
Requires(preun): /usr/bin/readlink /usr/bin/rm
Requires(verify): /usr/bin/awk /usr/bin/readlink

%description
KPGLIBC optimized routines for Kunpeng processors. Installation selects the
CPU-specific library and keeps time routines only on verified OS releases.

%prep
%autosetup -n %{name}-%{version}

%build
bash build.sh

%install
install -d %{buildroot}%{kpglibc_libdir}
for variant in %{kpglibc_variants} time; do
    library="output/libkpglibc_$variant.so"
    if [ ! -s "$library" ] || [ "$(readlink "$library")" != "libkpglibc_$variant.so.%{version}" ]; then
        echo "Missing or unexpected KPGLIBC library: $library" >&2
        exit 1
    fi
    cp -a "$library.%{version}" %{buildroot}%{kpglibc_libdir}/
done
cp -a output/libkpglibc_time.so %{buildroot}%{kpglibc_libdir}/

%define select_kpglibc %{expand:
cpu=$(awk '/^CPU implementer[[:space:]]*:/ { vendor = $NF }
           /^CPU part[[:space:]]*:/ { print vendor "-" $NF; exit }' /proc/cpuinfo)
case "$cpu" in
    0x48-0xd01) variant=neon ;;
    0x48-0xd02) variant=sve ;;
    0x48-0xd06) variant=sve_950 ;;
    *) echo "Unsupported Kunpeng CPU: ${cpu:-unknown}" >&2; exit 1 ;;
esac
lib=%{kpglibc_libdir}
link="$lib/libkpglibc.so"
selected="libkpglibc_$variant.so.%{version}"
}

# The generic link is generated at install time. Check its target against the RPM file list.
%define check_kpglibc_link %{expand:
kpglibc_owns() {
    rpm -ql %{name} | path="$1" awk '$0 == ENVIRON["path"] { found = 1 } END { exit !found }'
}
if [ -e "$link" ] || [ -L "$link" ]; then
    target=$(readlink "$link" || :)
    target=${target#%{kpglibc_libdir}/}
    case "$target" in
        libkpglibc_neon.so.*|libkpglibc_sve.so.*|libkpglibc_sve_950.so.*) ;;
        *) target= ;;
    esac
    if [ -z "$target" ] || ! kpglibc_owns "$lib/$target"; then
        echo "Refusing to replace $link. Check its target and back it up before retrying." >&2
        exit 1
    fi
fi
}

# Match the full openEuler service pack. Never execute os-release as shell code.
%define select_kpglibc_time %{expand:
os=$(awk -F= '
    /^(ID|VERSION|VERSION_ID)=/ {
        value = substr($0, length($1) + 2)
        if (value ~ /^".*"$/ || value ~ /^\\047.*\\047$/)
            value = substr(value, 2, length(value) - 2)
        field[$1] = value
    }
    END { print tolower(field["ID"]) ":" field["VERSION_ID"] ":" field["VERSION"] }
' /etc/os-release 2>/dev/null) || os=
case "$variant:$os" in
    "neon:openeuler:22.03:22.03 (LTS-SP3)"|"sve:openeuler:22.03:22.03 (LTS-SP3)") keep_time=yes ;;
    "sve_950:openeuler:24.03:24.03 (LTS-SP2)"|sve_950:debian:12:*) keep_time=yes ;;
    *) keep_time=no ;;
esac
}

%pre
%{select_kpglibc}
%{check_kpglibc_link}
set -- "$lib/libkpglibc_time.so"
for name in %{kpglibc_variants} time; do
    set -- "$@" "$lib/libkpglibc_$name.so.%{version}"
done
for path do
    if { [ -e "$path" ] || [ -L "$path" ]; } && ! kpglibc_owns "$path"; then
        echo "Refusing to replace unowned KPGLIBC file: $path" >&2
        exit 1
    fi
done

%post
set -e
%{select_kpglibc}
%{check_kpglibc_link}
%{select_kpglibc_time}
post_error() {
    echo "KPGLIBC: $1. Fix the problem and reinstall with rpm -Uvh --replacepkgs <RPM>." >&2
    exit 1
}
test -s "$lib/$selected" || post_error "Missing or empty library $lib/$selected"
ln -sfnT "$selected" "$link" || post_error "Cannot link $link to $selected"
for name in %{kpglibc_variants}; do
    if [ "$name" != "$variant" ]; then
        path="$lib/libkpglibc_$name.so.%{version}"
        rm -f "$path" || post_error "Cannot remove $path"
    fi
done
if [ "$keep_time" = no ]; then
    rm -f "$lib/libkpglibc_time.so" "$lib/libkpglibc_time.so.%{version}" ||
        post_error "Cannot remove the time library from $lib"
fi

%preun
if [ "$1" -eq 0 ]; then
    link=%{kpglibc_libdir}/libkpglibc.so
    target=$(readlink "$link" || :)
    case "${target#%{kpglibc_libdir}/}" in
        libkpglibc_neon.so.%{version}|libkpglibc_sve.so.%{version}|libkpglibc_sve_950.so.%{version})
            rm -f "$link"
            ;;
    esac
fi

# Missing optional variants are valid, but the selected files must be usable.
%verifyscript
%{select_kpglibc}
%{select_kpglibc_time}
if [ "$(readlink "$link")" != "$selected" ] || [ ! -s "$link" ]; then
    echo "Expected $link -> $selected" >&2
    exit 1
fi
time_link="$lib/libkpglibc_time.so"
if [ "$keep_time" = yes ]; then
    if [ "$(readlink "$time_link")" != "libkpglibc_time.so.%{version}" ] || [ ! -s "$time_link" ]; then
        echo "Missing or invalid KPGLIBC time library" >&2
        exit 1
    fi
else
    for path in "$time_link" "$time_link.%{version}"; do
        if [ -e "$path" ] || [ -L "$path" ]; then
            echo "Unexpected $path on this CPU and OS. Reinstall the KPGLIBC RPM." >&2
            exit 1
        fi
    done
fi

%files
%license COPYING
%license LICENSES
%dir /usr/local/kpglibc
%dir %{kpglibc_libdir}
%missingok %{kpglibc_libdir}/libkpglibc_neon.so.%{version}
%missingok %{kpglibc_libdir}/libkpglibc_sve.so.%{version}
%missingok %{kpglibc_libdir}/libkpglibc_sve_950.so.%{version}
%missingok %{kpglibc_libdir}/libkpglibc_time.so
%missingok %{kpglibc_libdir}/libkpglibc_time.so.%{version}
