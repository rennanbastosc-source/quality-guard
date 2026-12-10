#!/usr/bin/env bash
# Liga as skills do plugin (quality-guard, create-pr, merge-pr) ao Antigravity, apontando para
# skills/ DESTE clone: um `git pull` atualiza o Antigravity junto, sem reinstalar nada.
#
# Uso: scripts/install-antigravity.sh [--check | --uninstall]
#   (sem opção)  cria ou corrige os links em ~/.gemini/config/skills
#   --check      só confere; sai 1 se algum link falta ou aponta para outro lugar
#   --uninstall  remove só os links que apontam para este clone
#
# Leva só as skills. O hook que lembra a quality-guard antes do commit é do Claude Code e não
# vai para o Antigravity. Uma pasta de verdade com o nome de uma skill (cópia manual) nunca é
# sobrescrita: o script avisa e sai 1, e a decisão de apagar a cópia é sua.
# AGY_SKILLS_DIR troca o destino (usado nos testes).
set -uo pipefail

SKILLS=(quality-guard create-pr merge-pr)
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
DEST="${AGY_SKILLS_DIR:-$HOME/.gemini/config/skills}"
MODE="${1:-install}"

case "$MODE" in
  install|--check|--uninstall) ;;
  *) echo "uso: $0 [--check | --uninstall]" >&2; exit 2 ;;
esac

if [ ! -d "$(dirname "$DEST")" ]; then
  echo "Antigravity não encontrado: $(dirname "$DEST") não existe (instale e abra o Antigravity antes)." >&2
  exit 1
fi
[ "$MODE" = install ] && mkdir -p "$DEST"

status=0
for s in "${SKILLS[@]}"; do
  target="$ROOT/skills/$s"
  link="$DEST/$s"
  current=""
  [ -L "$link" ] && current="$(readlink "$link")"

  case "$MODE" in
    --uninstall)
      if [ -L "$link" ] && [ "$current" = "$target" ]; then
        rm "$link" && echo "removido  $s"
      else
        echo "ignorado  $s (não é link para este clone)"
      fi
      ;;
    --check)
      if [ -L "$link" ] && [ "$current" = "$target" ] && [ -e "$link" ]; then
        echo "ok       $s -> $target"
      else
        echo "falta    $s (esperado link para $target)"
        status=1
      fi
      ;;
    install)
      if [ -L "$link" ] && [ "$current" = "$target" ]; then
        echo "ok       $s"
      elif [ -L "$link" ]; then
        ln -sfn "$target" "$link" && echo "corrigido $s (apontava para $current)"
      elif [ -e "$link" ]; then
        echo "recusado $s: $link é uma pasta ou arquivo de verdade, não um link; apague ou mova a cópia e rode de novo" >&2
        status=1
      else
        ln -s "$target" "$link" && echo "criado   $s -> $target"
      fi
      ;;
  esac
done
exit "$status"
