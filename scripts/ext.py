import py7zr,glob,os,sys
for n in sys.argv[1:]:
    f=f'{n}/{n}.7z'
    with py7zr.SevenZipFile(f) as z:
        names=z.getnames(); assert all('..' not in x and not x.startswith('/') for x in names)
        z.extractall(n)
    print(n,names)
