#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${ANDROID_JAR:?android-35/android.jar}" "${TOOLS:?Android build-tools 35}" "${KEYSTORE:?path to PKCS12}" "${PASSFILE:?password file}"
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
mkdir -p "$D/classes" "$D/dex" dist
"$TOOLS/aapt2" compile --dir android/res -o "$D/res.zip"
"$TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest android/AndroidManifest.xml -A ui -0 gz -0 wasm -o "$D/app.apk" "$D/res.zip"
java -m jdk.compiler/com.sun.tools.javac.Main -encoding UTF-8 -source 8 -target 8 -bootclasspath "$ANDROID_JAR:$TOOLS/core-lambda-stubs.jar" -d "$D/classes" android/*.java
"$TOOLS/d8" --release --min-api 26 --lib "$ANDROID_JAR" --output "$D/dex" "$D"/classes/com/raha/voice/*.class
(cd "$D/dex" && zip -q -0 "$D/app.apk" classes*.dex)
"$TOOLS/zipalign" -f 4 "$D/app.apk" "$D/aligned.apk"
APK=dist/RahaVoice-0.4.0.apk
"$TOOLS/apksigner" sign --ks "$KEYSTORE" --ks-pass "file:$PASSFILE" --out "$APK" "$D/aligned.apk"
"$TOOLS/apksigner" verify --verbose --print-certs "$APK"
"$TOOLS/aapt" dump badging "$APK" | sed -n "1,25p"
