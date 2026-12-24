#!/bin/zsh
# Compila o filme (padrao) ou a trilha: ./compilar.sh [trilha]. Todo .cpp de src/assets entra sozinho.
set -e
cd "$(dirname "$0")"; mkdir -p build audio
if [[ $1 == trilha ]]; then clang++ -std=c++17 -O3 -Isrc -Isrc/audio src/audio/trilha.cpp -o build/trilha; exit; fi
F=(-std=c++17 -O3 -ffast-math -fobjc-arc -Wall -Wno-unused -Isrc "-DPROJ_ROOT=\"$PWD\""); [[ -f src/engine/.desenho ]] && F+=(-DESTILO_DESENHO)
OBJ=()
for s in src/engine/renderer.mm src/engine/mesh.cpp src/film/filme.cpp src/assets/*.cpp(N); do o=build/${s:t}.o; OBJ+=($o); if [[ ! -f $o || $s -nt $o || -n "$(find src \( -name '*.h' -o -name '*.inl' \) -newer $o -print -quit)" ]]; then clang++ $F -c $s -o $o; fi; done
clang++ $OBJ -framework Metal -framework Foundation -framework CoreGraphics -framework ImageIO -framework CoreFoundation -o build/filme
