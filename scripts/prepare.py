#!/usr/bin/env python3
"""
Prepare the LineageOS 18.1 tree for Nubia Z17 Lite (nx591j).

Usage: prepare.py <los_src_root> <work_dir>

<work_dir> must contain:
  vendor-nx591j-old     (denis-spitsin/android_vendor_nubia_nx591j, cm-14.1)
  vendor-common-old     (denis-spitsin/android_vendor_nubia_msm8976-common, cm-14.1)

<los_src_root> must already contain:
  device/nubia/nx591j
  device/nubia/msm8976-common          (WangPangZi-cn, Android 11 tree)
  kernel/nubia/msm8976
  vendor/nubia/msm8976-common          (WangPangZi-cn, Android 11 vendor blobs)

This script:
  1. Patches the common Android 11 device tree for nx591j differences.
  2. Builds vendor/nubia/nx591j from the full cm-14.1 nx591j blob dump.
  3. Extends vendor/nubia/msm8976-common with missing family blobs (RIL, IMS,
     CNE/DPM, media, ...) from the cm-14.1 common vendor dump.
  4. Resolves destination conflicts: nx591j stock blobs win over Z11 Max blobs.
"""
import os
import re
import shutil
import sys

A11_COMMON = "vendor/nubia/msm8976-common"
NX = "vendor/nubia/nx591j"

COPY_RE = re.compile(r"^\s*(vendor/nubia/[^/]+/proprietary/[^:]+):(.+?)\s*\\?\s*$")


def norm_dst(dst):
    """Return a canonical destination path: 'vendor/...' or 'system/...'."""
    dst = dst.strip()
    for tok, prefix in (
        ("$(TARGET_COPY_OUT_VENDOR)/", "vendor/"),
        ("$(TARGET_COPY_OUT_SYSTEM)/", "system/"),
        ("$(TARGET_COPY_OUT_PRODUCT)/", "product/"),
        ("$(TARGET_COPY_OUT_ODM)/", "odm/"),
    ):
        if dst.startswith(tok):
            return prefix + dst[len(tok):]
    if dst.startswith("system/"):
        return dst
    if dst.startswith("vendor/"):
        return "vendor/" + dst[len("vendor/"):]
    return "system/" + dst


def out_path(canon):
    """Convert canonical dest to an Android.mk destination expression."""
    if canon.startswith("vendor/"):
        return "$(TARGET_COPY_OUT_VENDOR)/" + canon[len("vendor/"):]
    if canon.startswith("system/"):
        return "$(TARGET_COPY_OUT_SYSTEM)/" + canon[len("system/"):]
    return canon


def parse_mk(path):
    """Return list of (src_rel_to_proprietary, canonical_dest, orig_line)."""
    entries = []
    if not os.path.exists(path):
        return entries
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.lstrip().startswith("#"):
            continue
        m = COPY_RE.match(line.rstrip("\n"))
        if not m:
            continue
        src, dst = m.group(1), m.group(2)
        rel = src.split("/proprietary/", 1)[1]
        entries.append((rel, norm_dst(dst), line.strip()))
    return entries


def write_copy_mk(path, tree, entries, header):
    lines = [header, ""]
    lines.append("PRODUCT_COPY_FILES += \\")
    for i, (rel, canon) in enumerate(entries):
        suffix = " \\" if i < len(entries) - 1 else ""
        lines.append("    %s/proprietary/%s:%s%s"
                     % (tree, rel, out_path(canon), suffix))
    lines.append("")
    open(path, "w").write("\n".join(lines))


def main():
    los, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    common_tree = os.path.join(los, "device/nubia/msm8976-common")
    a11_vendor = os.path.join(los, A11_COMMON)
    nx_vendor = os.path.join(los, NX)
    old_nx = os.path.join(work, "vendor-nx591j-old")
    old_common = os.path.join(work, "vendor-common-old")

    # ---------------------------------------------------------------- 1. patch
    mk_path = os.path.join(common_tree, "msm8976.mk")
    text = open(mk_path).read()
    old_block = (
        "PRODUCT_COPY_FILES += \\\n"
        "    $(LOCAL_PATH)/audio/mixer_paths.xml:$(TARGET_COPY_OUT_VENDOR)/etc/mixer_paths.xml \\\n"
        "    $(LOCAL_PATH)/audio/mixer_paths_wcd9335.xml:$(TARGET_COPY_OUT_VENDOR)/etc/mixer_paths_wcd9335.xml \\\n"
        "    $(LOCAL_PATH)/audio/audio_platform_info.xml:$(TARGET_COPY_OUT_VENDOR)/etc/audio_platform_info.xml \\\n"
        "    $(LOCAL_PATH)/audio/audio_platform_info_extcodec.xml:$(TARGET_COPY_OUT_VENDOR)/etc/audio_platform_info_extcodec.xml \\\n"
        "    $(LOCAL_PATH)/audio/tfa98xx.cnt:$(TARGET_COPY_OUT_VENDOR)/firmware/tfa98xx.cnt\n"
    )
    new_block = (
        "# nx591j ships its own audio_platform_info files (device/nubia/nx591j)\n"
        "ifeq ($(filter nx591j,$(TARGET_DEVICE)),)\n"
        "PRODUCT_COPY_FILES += \\\n"
        "    $(LOCAL_PATH)/audio/audio_platform_info.xml:$(TARGET_COPY_OUT_VENDOR)/etc/audio_platform_info.xml \\\n"
        "    $(LOCAL_PATH)/audio/audio_platform_info_extcodec.xml:$(TARGET_COPY_OUT_VENDOR)/etc/audio_platform_info_extcodec.xml\n"
        "endif\n"
        "PRODUCT_COPY_FILES += \\\n"
        "    $(LOCAL_PATH)/audio/mixer_paths.xml:$(TARGET_COPY_OUT_VENDOR)/etc/mixer_paths.xml \\\n"
        "    $(LOCAL_PATH)/audio/mixer_paths_wcd9335.xml:$(TARGET_COPY_OUT_VENDOR)/etc/mixer_paths_wcd9335.xml \\\n"
        "    $(LOCAL_PATH)/audio/tfa98xx.cnt:$(TARGET_COPY_OUT_VENDOR)/firmware/tfa98xx.cnt\n"
    )
    if new_block not in text:
        if old_block not in text:
            print("WARNING: audio block not found in msm8976.mk; patch skipped")
        else:
            text = text.replace(old_block, new_block)
            open(mk_path, "w").write(text)
            print("patched", mk_path)
    # device tree makefile include guard for nx589j in common Android.mk
    if not os.path.exists(os.path.join(common_tree, "Android.mk")):
        raise SystemExit("missing common tree Android.mk")

    # ------------------------------------------------------- 2. vendor/nx591j
    if os.path.exists(nx_vendor):
        # keep only what we are about to regenerate
        for name in ("nx591j-vendor.mk", "Android.mk", "BoardConfigVendor.mk"):
            p = os.path.join(nx_vendor, name)
            if os.path.exists(p):
                os.remove(p)
    os.makedirs(os.path.join(nx_vendor, "proprietary"), exist_ok=True)
    shutil.copytree(os.path.join(old_nx, "proprietary"),
                    os.path.join(nx_vendor, "proprietary"), dirs_exist_ok=True)

    a11_entries = parse_mk(os.path.join(a11_vendor, "msm8976-common-vendor.mk"))
    a11_dest = {canon: rel for rel, canon, _ in a11_entries}

    nx_entries = parse_mk(os.path.join(old_nx, "nx591j-vendor.mk"))
    nx_rules = []
    nx_dest = set()
    overwritten = 0
    missing = 0
    # The BCM2079x NFC HAL is built from source (hardware/broadcom/nfc) and
    # installs to the same path, so do not copy the old stock blob.
    skip_dest = {"system/lib64/hw/nfc_nci.bcm2079x.default.so"}
    for rel, canon, orig in nx_entries:
        src_file = os.path.join(nx_vendor, "proprietary", rel)
        if not os.path.isfile(src_file):
            print("MISSING nx591j blob:", rel)
            missing += 1
            continue
        if canon in skip_dest:
            print("SKIP nx591j blob (built from source):", canon)
            continue
        if canon in a11_dest:
            # prefer the nx591j stock blob for this destination
            dst_file = os.path.join(a11_vendor, "proprietary", a11_dest[canon])
            os.makedirs(os.path.dirname(dst_file), exist_ok=True)
            shutil.copyfile(src_file, dst_file)
            overwritten += 1
        elif canon in nx_dest:
            continue
        else:
            nx_dest.add(canon)
            nx_rules.append((rel, canon))

    write_copy_mk(
        os.path.join(nx_vendor, "nx591j-vendor.mk"), NX, nx_rules,
        "# Automatically generated by scripts/prepare.py from the NX591J stock blobs")
    open(os.path.join(nx_vendor, "BoardConfigVendor.mk"), "w").write(
        "# Automatically generated\n")
    open(os.path.join(nx_vendor, "Android.mk"), "w").write(
        "LOCAL_PATH := $(call my-dir)\n")

    # ------------------------------------------ 3. extra common family blobs
    old_common_entries = parse_mk(os.path.join(old_common, "msm8976-common-vendor.mk"))
    extra_rules = []
    extra_dest = set()
    extra_missing = 0
    for rel, canon, orig in old_common_entries:
        src_file = os.path.join(old_common, "proprietary", rel)
        if not os.path.isfile(src_file):
            print("MISSING old-common blob:", rel)
            extra_missing += 1
            continue
        if canon in a11_dest or canon in nx_dest or canon in extra_dest:
            continue
        dst_file = os.path.join(a11_vendor, "proprietary", rel)
        if not os.path.exists(dst_file):
            os.makedirs(os.path.dirname(dst_file), exist_ok=True)
            shutil.copyfile(src_file, dst_file)
        extra_dest.add(canon)
        extra_rules.append((rel, canon))

    write_copy_mk(
        os.path.join(a11_vendor, "msm8976-common-extra.mk"), A11_COMMON, extra_rules,
        "# Automatically generated by scripts/prepare.py: family blobs missing from the\n"
        "# Z11 Max Android 11 vendor tree (RIL, IMS, CNE/DPM, media, ...)")

    print("A11 common copy entries : %d" % len(a11_entries))
    print("nx591j copy rules       : %d (overrode %d Z11 Max files, %d missing)"
          % (len(nx_rules), overwritten, missing))
    print("extra common copy rules : %d (%d missing)" % (len(extra_rules), extra_missing))

    # 4. kernel BCM2079x framing fix
    patch_bcm2079x_kernel(los)


def patch_bcm2079x_kernel(los):
    # This chip runs in Nubia "raw" mode: it sends raw NCI packets over I2C
    # (e.g. 0x60 0x00 0x02 ...) with no HCIT type byte, and it does not expect
    # one on writes.  The LineageOS HAL (hardware/broadcom/nfc, bcm2079x) uses
    # the standard Broadcom packet framing instead: one read() returns a whole
    # packet [0x10][3-byte NCI header][payload] for NCI, or a raw HCI event
    # [0x04][event][len][payload], and writes start with a 0x10 NCI type byte.
    # So: read reads the header, inserts 0x10 before NCI packets, reads the
    # payload; write strips the leading 0x10 before sending it to the chip.
    kdrv = os.path.join(los, "kernel/nubia/msm8976/drivers/nubia/nfc/BCM2079X/bcm2079x-i2c.c")
    if os.path.exists(kdrv):
        ktext = open(kdrv).read()
        if "Nubia raw-mode fix v2" not in ktext:
            start = ktext.find("static ssize_t bcm2079x_dev_read(")
            end = ktext.find("static ssize_t bcm2079x_dev_write(")
            write_send = "\t/* Write data */\n\tret = i2c_master_send(bcm2079x_dev->client, tmp, count);"
            if start < 0 or end < 0 or end <= start or write_send not in ktext[end:]:
                print("WARNING: bcm2079x read/write not found; kernel patch skipped")
            else:
                new_read = '''static ssize_t bcm2079x_dev_read(struct file *filp, char __user *buf,
				  size_t count, loff_t *offset)
{
	struct bcm2079x_dev_t *bcm2079x_dev = filp->private_data;
	unsigned char tmp[MAX_BUFFER_SIZE];
	int total, len, ret;

	total = 0;
	len = 0;

	if (count > MAX_BUFFER_SIZE)
		count = MAX_BUFFER_SIZE;

	mutex_lock(&bcm2079x_dev->read_mutex);

	/* Nubia raw-mode fix v2: read the 3-byte header, add the 0x10 type
	 * byte for NCI packets, then read the payload length bytes.
	 */
	ret = i2c_master_recv(bcm2079x_dev->client, tmp, 3);
	if (ret == 3) {
		if (tmp[0] == PACKET_TYPE_HCIEV) {
			/* Raw HCI event: [0x04][event][len] + payload */
			len = tmp[2];
			total = 3;
		} else {
			/* Raw NCI: 3-byte NCI header; add the 0x10 type byte */
			len = tmp[2];
			tmp[3] = tmp[2];
			tmp[2] = tmp[1];
			tmp[1] = tmp[0];
			tmp[0] = PACKET_TYPE_NCI;
			total = 4;
		}
		if (len > 0 && (len + total) <= count) {
			ret = i2c_master_recv(bcm2079x_dev->client,
					      tmp + total, len);
			if (ret == len)
				total += len;
		}
	}

	mutex_unlock(&bcm2079x_dev->read_mutex);

	if (total > count || copy_to_user(buf, tmp, total)) {
		NFC_LOG_ERROR("copy failed, total = %d\\n", total);
		total = -EFAULT;
	}
	NFC_LOG_DEBUG("total:%d count:%zu\\n", total, count);
	return total;
}

'''
                new_write = ('''	/* Nubia raw-mode fix v2: the HAL writes a leading 0x10 NCI type
	 * byte; the raw-mode chip does not expect it on I2C.  Strip it.
	 */
	if (count > 0 && tmp[0] == PACKET_TYPE_NCI) {
		memmove(tmp, tmp + 1, count - 1);
		count--;
	}

''' + write_send)
                ktext = ktext[:start] + new_read + ktext[end:]
                ktext = ktext.replace(write_send, new_write, 1)
                open(kdrv, "w").write(ktext)
                print("patched", kdrv)
        else:
            print("kernel bcm2079x framing already patched")
    else:
        print("WARNING: kernel bcm2079x driver not found; kernel patch skipped")


if __name__ == "__main__":
    main()
