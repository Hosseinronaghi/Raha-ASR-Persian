#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
mkdir -p dist
if [ -n "${WVZIP:-}" ]; then cp "$WVZIP" "$D/wv.zip"; else
 curl -fsSL https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg -o "$D/wv.zip"
fi
echo "ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74  $D/wv.zip" | sha256sum -c -
unzip -jq "$D/wv.zip" 'lib/net462/Microsoft.Web.WebView2.Core.dll' 'lib/net462/Microsoft.Web.WebView2.WinForms.dll' 'build/native/x64/WebView2Loader.dll' 'LICENSE.txt' -d "$D"
opts=(-target:winexe -platform:x64 -optimize+ -win32icon:windows/voice.ico -r:System.Windows.Forms -r:System.Drawing)
mcs "${opts[@]}" -r:"$D/Microsoft.Web.WebView2.Core.dll" -r:"$D/Microsoft.Web.WebView2.WinForms.dll" -out:"$D/RahaVoice.exe" windows/Main.cs
files=()
for f in "$D"/*.dll "$D"/RahaVoice.exe "$D"/LICENSE.txt;do files+=("-resource:$f,payload/${f##*/}");done
for f in ui/* ui/data/*;do if [ -f "$f" ];then files+=("-resource:$f,payload/$f");fi;done
mcs "${opts[@]}" "${files[@]}" -out:dist/RahaVoice-0.4.0-win-x64.exe windows/Launcher.cs
