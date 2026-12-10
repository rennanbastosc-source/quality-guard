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
if [ "$MODE" = install ] && ! mkdir -p "$DEST"; then
  echo "não consegui criar $DEST" >&2
  exit 1
fi

# Um comando de escrita que falha marca a saída 1 em vez de passar por sucesso.
fail() { echo "falhou   $1" >&2; status=1; }

status=0
for s in "${SKILLS[@]}"; do
  target="$ROOT/skills/$s"
  link="$DEST/$s"
  current=""
  [ -L "$link" ] && current="$(readlink "$link")"

  case "$MODE" in
    --uninstall)
      if [ -L "$link" ] && [ "$current" = "$target" ]; then
        if rm "$link"; then echo "removido  $s"; else fail "$s: não consegui remover $link"; fi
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
      if [ ! -d "$target" ]; then
        echo "ausente  $s: $target não existe neste clone; nada foi ligado" >&2
        status=1
      elif [ -L "$link" ] && [ "$current" = "$target" ]; then
        echo "ok       $s"
      elif [ -L "$link" ]; then
        if ln -sfn "$target" "$link"; then echo "corrigido $s (apontava para $current)"; else fail "$s: não consegui corrigir $link"; fi
      elif [ -e "$link" ]; then
        echo "recusado $s: $link é uma pasta ou arquivo de verdade, não um link; apague ou mova a cópia e rode de novo" >&2
        status=1
      else
        if ln -s "$target" "$link"; then echo "criado   $s -> $target"; else fail "$s: não consegui criar $link"; fi
      fi
      ;;
  esac
done
exit "$status"
