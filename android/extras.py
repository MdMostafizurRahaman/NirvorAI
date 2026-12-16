from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mobile_match import Matcher
assets=Path('android/assets')
categories={
 'জামা কাপড়':['a shirt or t-shirt','a dress','a traditional sari','a long skirt','a sleeveless summer dress','clothing hanging on hangers','a pile of folded clothes','a sweater or jacket','a pair of pants or jeans','clothes laid out on a bed','a close up of patterned garment fabric'],
 'জুতা':['shoes','a sneaker','sandals or boots'],
 'ব্লিস্টার প্যাক':['a blister pack of tablets','a silver foil blister strip of capsules'],
 'ক্যাপসুলের মতো বস্তু':['a close up of a two color pill capsule','a pile of medicine capsules'],
 'হাতঘড়ি':['a wristwatch'],
 'চশমা':['a pair of eyeglasses','sunglasses'],
 'চাবি':['metal house keys on a keyring'],
 'প্যাকেট':['a packaged product box with printed text','a small cardboard carton with a printed label'],
 '':['a room','a person','a group of people','a face','a hand','a bed','a blanket or towel','a curtain','a wall','a floor','a chair','food','a book','a screen','a table','a bag','a street','a bottle','a sheet of paper','a sign','a toy','a blurry photo','a plain background','a computer keyboard','a remote control','a phone','candy','a pen','a coin','a car','an animal','a ball','a tree','a window','a plastic container','an electronic device']
}
names=list(categories)[:-1]
if __name__=='__main__':
 prompts=[v for group in categories.values() for v in group]
 vectors=Matcher(prompts).text
 with (assets/'extra.bin').open('wb') as f:
    for i,v in enumerate(vectors):
        k=next(k for k,group in categories.items() if prompts[i] in group)
        f.write(bytes([89+names.index(k) if k else 0]))
        f.write(v.astype('<f4').tobytes())
 (assets/'extra.txt').write_text('\n'.join(names),encoding='utf8')
