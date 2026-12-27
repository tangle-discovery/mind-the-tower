"""Many builders on one computer: their scripts wait for each other here. Does nothing unless SHOP_QUEUE is set."""
import os, sys, time
def _queue(n):
    """many builders on one computer: with SHOP_QUEUE=4 set, at most two long ones and two pictures run at a time and the rest wait their turn"""
    import fcntl
    quick = os.path.basename(sys.argv[0]) == 'view.py' or 'SHOP_QUICK' in os.environ; lane = [f'q{k}' for k in range(2)] if quick else range(max(1, n - 2))      # pictures have two places of their own, so a long check never holds them up
    while True:
        for k in lane:
            f = open(f'/tmp/shop_slot_{os.getuid()}_{k}', 'w')
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); os.environ['SHOP_QUEUE'] = ''; return f
            except OSError: f.close()
        time.sleep(.4)
slot = _queue(int(os.environ['SHOP_QUEUE'])) if os.environ.get('SHOP_QUEUE') else None
