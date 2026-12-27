#!/bin/bash
# a strip along the whole way: film.sh from to step
cd "$(dirname "$0")"; J=$(python -c "
import json,sys
a,b,s=map(float,sys.argv[1:4]); n=int(round((b-a)/s))+1
print(json.dumps([[f'f{i:02d}','strip',{'u':round(a+i*s,3),'sec':.5 if i==0 else 0}] for i in range(n)]))" $1 $2 $3)
rm -f look/film/*.jpg; nice -n 5 timeout ${4:-560} python shot.py look/film "$J" 'q=1&scale=1' && python sheet.py look/film.jpg 420 look/film/f*.jpg
