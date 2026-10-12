#!/bin/sh
# Root operator: provision an independent, forwarding-only SSH identity.
set -eu
public_key_path=${1:?Pass an Ed25519 PUBLIC key file}
engine_user=papilio-source-engine
engine_root=/opt/papilio-downloader/source-engine
key=$(cat "$public_key_path")
case "$key" in
  'ssh-ed25519 '*) ;;
  *) echo 'Expected an Ed25519 public key' >&2; exit 1 ;;
esac
if ! id "$engine_user" >/dev/null 2>&1; then
  useradd --system --create-home --home-dir "$engine_root/access" --shell /bin/sh "$engine_user"
fi
engine_group=$(id -gn "$engine_user")
install -d -m 750 -o "$engine_user" -g "$engine_group" "$engine_root/socket"
install -d -m 700 -o "$engine_user" -g "$engine_group" "$engine_root/access/.ssh"
authorized="$engine_root/access/.ssh/authorized_keys"
if [ -e "$authorized" ]; then
  echo 'Dedicated identity already has keys; inspect before replacing.' >&2
  exit 1
fi
printf 'restrict,port-forwarding,command="/bin/false" %s\n' "$key" > "$authorized"
chown "$engine_user:$engine_group" "$authorized"
chmod 600 "$authorized"
config=/etc/ssh/sshd_config.d/papilio-source-engine.conf
if [ -e "$config" ]; then
  echo 'Dedicated SSH policy exists; inspect before replacing.' >&2
  exit 1
fi
cat > "$config" <<'EOF'
# Applies exclusively to the independent source-engine forwarding identity.
Match User papilio-source-engine
    PasswordAuthentication no
    PubkeyAuthentication yes
    # OpenSSH needs the remote permission bit for Unix forwarding too.
    # PermitListen denies every TCP listener while Unix sockets stay allowed.
    AllowTcpForwarding remote
    PermitListen none
    AllowStreamLocalForwarding remote
    StreamLocalBindMask 0117
    StreamLocalBindUnlink yes
    AllowAgentForwarding no
    X11Forwarding no
    PermitTTY no
    MaxSessions 0
Match all
EOF
if ! /usr/sbin/sshd -t; then
  rm "$config"
  echo 'SSH policy rejected; server was not reloaded.' >&2
  exit 1
fi
systemctl reload ssh
printf 'Dedicated tunnel GID: %s\n' "$(id -g "$engine_user")"
