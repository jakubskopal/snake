// emu.ts - the toy CPU as a TypeScript interpreter loop, running countdown.hex.
// Run: node emu.ts   (Node 22.18 or newer runs TypeScript directly)

const mem = Uint8Array.from([0x1F,0x80,0x7E,0x90,0x4F,0x50,0x90,0x79,
                             0x60,0x50,0x90,0x90,0x70,0x69,0x00,0xFF]);
let pc = 0, a = 0, b = 0;   // b: the buttons (nothing presses them here)
const hex = (v: number) => v.toString(16).padStart(2, '0');
for (;;) {
  const ir = mem[pc];                 // fetch
  pc = (pc + 1) & 0xF;
  const op = ir >> 4, n = ir & 0xF;   // decode
  switch (op) {                       // execute
    case 0x0: process.exit();                 // HLT, any n
    case 0x1: a = mem[n]; break;              // LDA [n]
    case 0x2: a = (a + mem[n]) & 0xFF; break; // ADD [n]
    case 0x3: a = (a - mem[n]) & 0xFF; break; // SUB [n]
    case 0x4: mem[n] = a; break;              // STA [n]
    case 0x5: a = b; b = 0; break;            // BTN, any n
    case 0x6: pc = n; break;                  // JMP n
    case 0x7: if (a === 0) pc = n; break;     // JZ  n
    case 0x8: console.log(hex(a)); break;     // DSP, any n
    case 0x9: a = (a - 1) & 0xFF; break;      // DEC, any n
  }
}
