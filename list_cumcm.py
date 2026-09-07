import os
import sys
sys.stdout.reconfigure(encoding='utf-8')

root = os.path.join(os.getcwd(), 'extracted_cumcm', 'CUMCM解题方法与经验全集')
for dirpath, dirnames, filenames in os.walk(root):
    for f in filenames:
        p = os.path.join(dirpath, f)
        try:
            sz = os.path.getsize(p)
        except OSError:
            sz = -1
        print(f'{sz:>9}  {os.path.relpath(p, root)}')
