import { Chip, ExhibitDefs, FlowArrow, HatchBg, PALETTE, ServerPanel, Zone } from '../primitives';
import type { ExhibitDef } from '../registry';

/** Exhibit C — reading a file's mode from ls -l (step 3 of the MVP lab). */
function Stage({ stepIndex }: { stepIndex: number }) {
  const showOctal = stepIndex >= 1;
  const showWho = stepIndex >= 2;

  return (
    <svg viewBox="0 0 800 440" role="img" aria-label="Reading file permissions from ls -l and mapping them to octal digits.">
      <ExhibitDefs />
      <HatchBg />

      <Zone x={20} y={20} w={420} h={400} label="ls -l output" color="inner">
        <ServerPanel
          x={40}
          y={60}
          label="student@lab"
          lines={[
            '$ ls -l',
            '-rw-r--r-- 1 student student 5 hello.txt',
            showOctal ? '^ owner  ^ group  ^ other' : '',
            showOctal ? '6       4        4' : '',
          ].filter(Boolean)}
        />
        {showWho && (
          <g className="pop">
            <Chip x={44} y={210} label="owner can read + write" width={220} mono />
            <Chip x={44} y={240} label="group can read" width={160} mono />
            <Chip x={44} y={270} label="everyone else can read" width={200} mono />
          </g>
        )}
      </Zone>

      <Zone x={470} y={20} w={310} h={400} label="stat -c %a" color="middle">
        {showOctal && (
          <g className="pop">
            <ServerPanel x={492} y={70} label="student@lab" lines={['$ stat -c %a hello.txt', '644']} />
            <FlowArrow d="M420 140 C460 140 460 130 490 130" kind="success" anim />
          </g>
        )}
        {showOctal && (
          <g className="pop">
            <rect x={492} y={250} width={266} height={90} rx={10} fill={PALETTE.panel} stroke={PALETTE.ink} strokeWidth={1.6} />
            <text x={512} y={278} className="sub mono">
              mode
            </text>
            <text x={512} y={306} className="lbl mono" style={{ fontSize: 20 }}>
              6 4 4
            </text>
            <text x={512} y={328} className="sub">
              r+w · r · r
            </text>
          </g>
        )}
      </Zone>

      <text x={40} y={420} className="cap" fill={PALETTE.muted} style={{ fontSize: 12 }}>
        Each permission triple says who may read, write or execute a file
      </text>
    </svg>
  );
}

export const permissions: ExhibitDef = {
  id: 'permissions',
  letter: 'C',
  title: 'Reading a mode: rwx → 644',
  caption: 'A simplified model. Real access checks also consider the process owner and capabilities.',
  textVersion:
    'ls -l prints a permission string and a file listing. The owner triple rw-, the group triple r--, and the other triple r-- map to the octal digits 6, 4 and 4. stat -c %a prints those digits directly, and the bottom panel shows mode 644 meaning read and write for the owner and read for everyone else.',
  steps: [
    {
      id: 'listing',
      title: '1 · ls -l shows the mode column',
      narration: 'The first column is the type and permissions. The rest of the line names the owner, size and filename.',
      witnesses: { 'You type': 'ls -l', 'The system sees': 'a directory read with metadata' },
      highlight: ['listing'],
    },
    {
      id: 'octal',
      title: '2 · Each triple is one octal digit',
      narration: 'Read is 4, write is 2, execute is 1. A triple adds up to its digit, so rw- is 6 and r-- is 4.',
      witnesses: { 'You type': 'stat -c %a hello.txt', 'The system sees': 'mode bits 0644' },
      highlight: ['octal'],
    },
    {
      id: 'who',
      title: '3 · Who can do what',
      narration: 'The first triple belongs to the owner, the second to the group, and the third to everybody else.',
      witnesses: { 'You see': 'owner rw-, group r--, other r--', 'The system sees': 'three permission classes' },
      highlight: ['octal'],
    },
  ],
  Stage,
};
