#
# nx591j (Nubia Z17 Lite) - LineageOS 18.1
#

# Inherit from those products. Most specific first.
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)

# Inherit some common LineageOS stuff.
$(call inherit-product, vendor/lineage/config/common_full_phone.mk)

# Inherit device configuration
$(call inherit-product, device/nubia/nx591j/device.mk)

# Shipping API level (factory Android 7.1.1)
$(call inherit-product, $(SRC_TARGET_DIR)/product/product_launched_with_n_mr1.mk)

# Device identifier. This must come after all inclusions.
PRODUCT_BRAND := nubia
PRODUCT_DEVICE := nx591j
PRODUCT_NAME := lineage_nx591j
PRODUCT_MANUFACTURER := NUBIA
PRODUCT_MODEL := Nubia Z17 Lite

TARGET_VENDOR := nubia

PRODUCT_GMS_CLIENTID_BASE := android-nubia

PRODUCT_BUILD_PROP_OVERRIDES += \
    PRIVATE_BUILD_DESC="NX591-user 7.1.1 NMF26F eng.nubia.20190819.223440 release-keys" \
    TARGET_DEVICE="nx591j"

BUILD_FINGERPRINT := nubia/NX591J/NX591J:7.1.1/NMF26F/eng.nubia.20170905.150740:user/release-keys
