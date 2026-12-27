#!/usr/bin/env bash
set -euo pipefail

KUBECTL_VERSION="v1.36.1"
KIND_VERSION="v0.33.0"
ARGOCD_VERSION="v3.6.7"

has() { command -v "$1" >/dev/null 2>&1; }

install_mac() {
  if ! has brew; then
    echo "Install Homebrew from https://brew.sh, then run this again."
    exit 1
  fi
  git --version     >/dev/null 2>&1 || brew install git
  python3 --version >/dev/null 2>&1 || brew install python
  has docker  || brew install --cask docker-desktop
  has kubectl || brew install kubernetes-cli
  has kind    || brew install kind
  has argocd  || brew install argocd
}

# download_verified <name> <binary url> <expected sha256>
download_verified() {
  local name="$1" url="$2" sum="$3" tmp
  tmp="$(mktemp)"
  curl -fsSL "$url" -o "$tmp"
  echo "$sum  $tmp" | sha256sum --check --quiet
  sudo install -m 0755 "$tmp" "/usr/local/bin/$name"
  rm -f "$tmp"
}

install_wsl() {
  local arch base sum
  case "$(uname -m)" in
    x86_64)        arch="amd64" ;;
    aarch64|arm64) arch="arm64" ;;
    *) echo "Unsupported CPU: $(uname -m)"; exit 1 ;;
  esac

  sudo apt-get update
  sudo apt-get install -y git curl ca-certificates python3 python3-venv

  if ! has kubectl; then
    base="https://dl.k8s.io/release/$KUBECTL_VERSION/bin/linux/$arch"
    sum="$(curl -fsSL "$base/kubectl.sha256")"
    download_verified kubectl "$base/kubectl" "$sum"
  fi

  if ! has kind; then
    base="https://github.com/kubernetes-sigs/kind/releases/download/$KIND_VERSION"
    sum="$(curl -fsSL "$base/kind-linux-$arch.sha256sum" | awk '{print $1}')"
    download_verified kind "$base/kind-linux-$arch" "$sum"
  fi

  if ! has argocd; then
    base="https://github.com/argoproj/argo-cd/releases/download/$ARGOCD_VERSION"
    sum="$(curl -fsSL "$base/cli_checksums.txt" | awk -v f="argocd-linux-$arch" '$2 == f {print $1}')"
    download_verified argocd "$base/argocd-linux-$arch" "$sum"
  fi
}

case "$(uname -s)" in
  Darwin) install_mac ;;
  Linux)
    if grep -qi microsoft /proc/version && has apt-get; then
      install_wsl
    else
      echo "Only WSL with Ubuntu or Debian is supported on Linux."
      exit 1
    fi ;;
  *) echo "Unsupported system. On Windows, run this inside WSL."; exit 1 ;;
esac

echo
git --version
python3 --version
kubectl version --client
kind version
argocd version --client

if docker info >/dev/null 2>&1; then
  echo "Docker engine is running."
elif [ "$(uname -s)" = "Darwin" ]; then
  echo "Start Docker Desktop: open -a Docker"
else
  echo "Install Docker Desktop on Windows, start it, then enable"
  echo "Settings > Resources > WSL integration for this distro."
fi
