cd /tmp/g; python3 feed.py 2>/dev/null | ./atlas2 w/mesh.bin 4096 w/atlas.raw $(python3 flags.py) 2>&1 | tail -1; python3 fit3.py 2>&1 | grep -E "sheet|rror|File"
