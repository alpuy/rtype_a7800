import sys
b=bytearray(b'\xff'*4096)
ram=bytes.fromhex('a91785016cfcff')   # lda #$17 sta INPTCTRL jmp ($fffc)
code=bytes.fromhex('78d8a200')+b'\xbd\x40\xf0\x9d\x00\x18\xe8\xe0\x10\xd0\xf5\x4c\x00\x18'
b[0:len(code)]=code;b[0x40:0x40+len(ram)]=ram;b[0xffa:0x1000]=bytes([0,0xf0,0,0xf0,0,0xf0])
open(sys.argv[1],'wb').write(b)
