# LineageOS 18.1 (Android 11) for Nubia Z17 Lite (NX591J)

Community port of the Nubia Z11 Max (NX523J) LineageOS 18.1 device tree to the
Nubia Z17 Lite (NX591J, Snapdragon 653 / MSM8976).

Everything is built on GitHub Actions (`.github/workflows/build.yml`).
The phone runs an unofficial LineageOS 14.1 (Android 7.1.2) from 2018 at the
time of the port; no Android 11 ROM existed for nx591j before this.

## Sources used

| Component | Source |
| --- | --- |
| LineageOS 18.1 base | `LineageOS/android` branch `lineage-18.1` (shallow sync) |
| Common device tree (Android 11) | `WangPangZi-cn/android_device_nubia_msm8976-common` |
| nx591j device tree | `device/nubia/nx591j` in this repo, adapted from `Cyborg2017/android_device_nubia_nx591j` (MoKee Q / Android 10) |
| Kernel | `nubia-development/android_kernel_nubia_msm8976` branch `nubia_msm8976_q-dev` (`lineageos_nx591j_defconfig`) |
| Vendor blobs (base, Android 11) | `WangPangZi-cn/android_vendor_nubia_msm8976-common` (Z11 Max, trimmed) |
| Vendor blobs (nx591j stock) | `denis-spitsin/android_vendor_nubia_nx591j` branch `cm-14.1` (from the nx591j stock ROM) |
| Vendor blobs (family extras) | `denis-spitsin/android_vendor_nubia_msm8976-common` branch `cm-14.1` (RIL, IMS, CNE/DPM, media, ...) |
| QCOM HALs | `hardware/qcom/{audio,display,media}` branch `lineage-18.1-caf-msm8952`, `device/qcom/sepolicy-legacy` branch `lineage-16.0` (local manifest `scripts/nx591j.xml`) |

`scripts/prepare.py` merges the vendor blobs at build time, maps the cm-14.1
destination paths to the Android 11 system/vendor layout, and resolves
destination conflicts in favour of the nx591j stock blobs.

## Build

Trigger the `build-lineageos-18.1-nx591j` workflow (push to `main` or manual
dispatch). Artifacts: `lineage-18.1-*.zip`, `boot.img`, `recovery.img`,
`sha256sums.txt`.

Runner: `ubuntu-22.04` (4 cores, 16 GB RAM, ~86 GB free disk).

## Flash

Prerequisites: unlocked bootloader, USB data cable, `adb` and `fastboot` with
udev rules (NixOS: `programs.adb.enable = true;` and add the user to the
`adbusers` group).

Do not use `adb sideload` with the built Lineage recovery. Its adb stays
`offline`, the phone re-enumerates on USB every few seconds, and sideload fails.
Flash `boot` and `system` directly with fastboot instead:

1. Put the phone in bootloader mode (Volume Down + Power).
2. Unlock the bootloader. The unlock does not persist: the bootloader locks
   again on every boot, so repeat this step each time you enter the bootloader.

   ```bash
   fastboot oem nubia_unlock NUBIA_NX591J
   fastboot oem device-info   # check: Nubia device unlocked: true
   ```

3. Build a raw `system` image from the ROM zip (`system.new.dat.br` +
   `system.transfer.list`, block size 4096, sparse image). The updater-script
   only writes `system` and `boot`; there is no `vendor` update.
4. Flash `boot` and `system`. The max download size is 512 MB, so use
   `-S 256M` (fastboot sends `system` in sparse chunks):

   ```bash
   fastboot -S 256M flash boot boot.img
   fastboot -S 256M flash system system.img
   ```

5. Wipe `userdata` and `cache`, then format them. A bare `fastboot erase` can
   leave the partition without a filesystem, and the phone will not finish
   booting (`/data` falls back to tmpfs). Run `format` (or `erase` then
   `format`) while the bootloader is still unlocked:

   ```bash
   fastboot format cache
   fastboot format userdata
   ```

6. Reboot:

   ```bash
   fastboot reboot
   adb devices   # phone should show as "device" once it boots
   ```

Verified on the phone with the 20261227 build: Android 11 boots, and `adb`
works (`ro.build.version.release=11`,
`ro.lineage.version=18.1-20261227-UNOFFICIAL-nx591j`, device `nx591j`).

## Status

Port in progress - see the GitHub Actions runs for the current build state.
