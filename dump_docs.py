import os
import sys
import shutil
sys.stdout.reconfigure(encoding='utf-8')

SRC = os.path.join(os.getcwd(), 'extracted_cumcm', 'CUMCM解题方法与经验全集')
OUT = os.path.join(os.getcwd(), '_docs')
os.makedirs(OUT, exist_ok=True)

# Collect md files, dump content to ASCII-named files
i = 0
for dirpath, dirnames, filenames in os.walk(SRC):
    for f in filenames:
        if f.lower().endswith('.md'):
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, SRC)
            i += 1
            ascii_name = f'{i:02d}.md'
            with open(p, encoding='utf-8') as fh:
                content = fh.read()
            with open(os.path.join(OUT, ascii_name), 'w', encoding='utf-8') as fh:
                fh.write(f'# SOURCE: {rel}\n\n' + content)
            print(f'{ascii_name}  <-  {rel}')

print('total md:', i)
