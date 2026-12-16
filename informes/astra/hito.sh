set -eu
file=informes/astra-progreso.md
INICIO=$(awk 'NR==1{print $3}' "$file")
m=$(( ($(date +%s) - INICIO) / 60 ))
printf '\n### Minuto %s · %s · %s\n\n%s\n' "$m" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" "$2" >> "$file"
