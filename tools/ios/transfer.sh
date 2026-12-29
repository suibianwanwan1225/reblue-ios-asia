#!/usr/bin/env bash
# Only invoked by the explicitly requested program job. Never print inputs,
# signed URLs, the passphrase, compiler diagnostics or unencrypted artifacts.
set -euo pipefail
umask 077
work="$PWD/out/ios-private"
mkdir -p "$work"
cd "$work"
key="${BUILD_KEY:?missing temporary passphrase}"
url="${INPUT_URL:-}"
unset BUILD_KEY INPUT_URL
[[ "$key" =~ ^[a-f0-9]{64}$ ]]
export GNUPGHOME="$work/gnupg"
mkdir -p "$GNUPGHOME"
crypt() {
  printf '%s\n' "$key" | gpg --batch --no-symkey-cache --pinentry-mode loopback \
    --passphrase-fd 0 "$@"
}

case "$1" in
  receive)
    [[ "$url" == https://release-assets.githubusercontent.com/* ]]
    [[ "$INPUT_SHA256" =~ ^[a-f0-9]{64}$ ]]
    command -v gpg >/dev/null
    curl --proto '=https' --silent --fail --retry 2 --max-filesize 67108864 \
      --output inputs.gpg "$url"
    echo "$INPUT_SHA256  inputs.gpg" | shasum -a 256 -c -
    crypt --output asia-inputs.zip --decrypt inputs.gpg
    ;;
  send)
    if [[ "$BUILD_STATUS" == success ]]; then
      test -x device/reblue.app/reblue
      test ! -e device/reblue.app/game
      mkdir Payload
      mv device/reblue.app Payload/reblue.app
      zip -qr program.zip Payload
      result=program.zip
    else
      result=build.log
    fi
    crypt --cipher-algo AES256 --compress-algo none --output result.gpg --symmetric "$result"
    ;;
  *) exit 2 ;;
esac
