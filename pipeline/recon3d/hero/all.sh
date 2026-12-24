cd /tmp/hero; python3 body.py | grep height | cut -c1-30; python3 hair.py 2>&1 | tail -1; python3 face.py 2>&1 | tail -1; python3 export_move.py >/dev/null; python3 packh.py 2>&1 | tail -1
