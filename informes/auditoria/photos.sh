set -e
for img in casos/benchmark"$1"/*.jpg casos/{atardecer,ladera-pizarra}/photo.jpg; do
  id=$(basename "$img" .jpg)
  if [ "$id" = photo ]; then id=$(basename "$(dirname "$img")"); fi
  uv run skills/orbis-terrae/scripts/measure.py survey --source streetview --image "$img" --out-dir "/tmp/orbis-$1/$id"
done
