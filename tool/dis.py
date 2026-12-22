import sys
N="BRK ORA JAM SLO NOP ORA ASL SLO PHP ORA ASL ANC NOP ORA ASL SLO BPL ORA JAM SLO NOP ORA ASL SLO CLC ORA NOP SLO NOP ORA ASL SLO JSR AND JAM RLA BIT AND ROL RLA PLP AND ROL ANC BIT AND ROL RLA BMI AND JAM RLA NOP AND ROL RLA SEC AND NOP RLA NOP AND ROL RLA RTI EOR JAM SRE NOP EOR LSR SRE PHA EOR LSR ALR JMP EOR LSR SRE BVC EOR JAM SRE NOP EOR LSR SRE CLI EOR NOP SRE NOP EOR LSR SRE RTS ADC JAM RRA NOP ADC ROR RRA PLA ADC ROR ARR JMP ADC ROR RRA BVS ADC JAM RRA NOP ADC ROR RRA SEI ADC NOP RRA NOP ADC ROR RRA NOP STA NOP SAX STY STA STX SAX DEY NOP TXA XAA STY STA STX SAX BCC STA JAM SHA STY STA STX SAX TYA STA TXS TAS SHY STA SHX SHA LDY LDA LDX LAX LDY LDA LDX LAX TAY LDA TAX LAX LDY LDA LDX LAX BCS LDA JAM LAX LDY LDA LDX LAX CLV LDA TSX LAS LDY LDA LDX LAX CPY CMP NOP DCP CPY CMP DEC DCP INY CMP DEX AXS CPY CMP DEC DCP BNE CMP JAM DCP NOP CMP DEC DCP CLD CMP NOP DCP NOP CMP DEC DCP CPX SBC NOP ISC CPX SBC INC ISC INX SBC NOP SBC CPX SBC INC ISC BEQ SBC JAM ISC NOP SBC INC ISC SED SBC NOP ISC NOP SBC INC ISC".split()
def mode(op):
    m=op&31
    if op in(0x20,):return 'abs'
    if op==0x6c:return 'ind'
    if op in(0,0x40,0x60):return 'imp'
    if m==0x10:return 'rel'
    if m in(0,2):return 'imm' if op&0x80 or m==0 else 'imp'
    if m in(1,3):return 'izx'
    if m in(4,5,6,7):return 'zp'
    if m in(8,0x18,0x1a,0xa,0x12):return 'imp'
    if m in(9,11):return 'imm'
    if m in(12,13,14,15):return 'abs'
    if m in(0x11,0x13):return 'izy'
    if m in(0x14,0x15,0x16,0x17):return 'zpy' if (op&0xc2)==0x82 else 'zpx'
    if m in(0x19,0x1b):return 'aby'
    return 'aby' if (op&0xc2)==0x82 else 'abx'
LEN=dict(imp=1,imm=2,zp=2,zpx=2,zpy=2,izx=2,izy=2,rel=2,abs=3,abx=3,aby=3,ind=3)
F=dict(imp='',imm='#$%02x',zp='$%02x',zpx='$%02x,x',zpy='$%02x,y',izx='($%02x,x)',izy='($%02x),y',rel='$%04x',abs='$%04x',abx='$%04x,x',aby='$%04x,y',ind='($%04x)')
def dis(r,a):
    op=r[a];m=mode(op);l=LEN[m];v=r[a+1] if l==2 else r[a+1]|r[a+2]<<8 if l==3 else None
    if m=='rel':v=(a+2+(v^128)-128)&65535
    return N[op],m,l,v,(N[op].lower()+' '+(F[m]%v if v is not None else '')).strip()
if __name__=='__main__':
    r=open(sys.argv[1],'rb').read()+b'\0\0\0';a=int(sys.argv[2],16);e=int(sys.argv[3],16)
    while a<e:
        n,m,l,v,t=dis(r,a);print('%04x %-9s %s'%(a,r[a:a+l].hex(' '),t));a+=l
