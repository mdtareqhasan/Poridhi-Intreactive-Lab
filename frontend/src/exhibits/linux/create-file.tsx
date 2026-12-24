import { Chip, ExhibitDefs, FileBox, FlowArrow, HatchBg, PALETTE, ServerPanel, Zone } from '../primitives';
import type { ExhibitDef } from '../registry';

/** Exhibit B — creating a file and writing content into it (step 2 of the MVP lab). */
function Stage({ stepIndex }: { stepIndex: number }) {
  const showMkdir = stepIndex >= 1;
  const showTouch = stepIndex >= 2;
  const showWrite = stepIndex >= 3;

  return (
    <svg viewBox="0 0 800 440" role="img" aria-label="Creating a directory and a file, then writing content into it.">
      <ExhibitDefs />
      <HatchBg />

      <Zone x={20} y={20} w={360} h={400} label="your session" color="inner">
        <ServerPanel
          x={40}
          y={60}
          label="student@lab"
          lines={
            showWrite
              ? ['$ mkdir -p demo', '$ touch hello.txt', "$ echo hello > hello.txt", '$ cat hello.txt', 'hello']
              : showTouch
                ? ['$ mkdir -p demo', '$ touch hello.txt']
                : showMkdir
                  ? ['$ mkdir -p demo']
                  : ['$ ']
          }
        />
      </Zone>

      <Zone x={410} y={20} w={370} h={400} label="/home/student" color="middle">
        {showMkdir && (
          <g className="pop">
            <rect x={440} y={80} width={150} height={64} rx={10} fill={PALETTE.panel} stroke={PALETTE.ink} strokeWidth={1.6} />
            <text x={515} y={118} textAnchor="middle" className="lbl mono">
              demo/
            </text>
            <Chip x={440} y={152} label="directory created" width={150} mono />
          </g>
        )}

        {showTouch && (
          <g className="pop">
            <FileBox x={640} y={80} label="hello.txt" />
            <Chip x={620} y={160} label="empty file" width={110} mono />
          </g>
        )}

        {showWrite && (
          <g className="pop">
            <rect x={430} y={250} width={300} height={110} rx={10} fill="#0b0c0a" stroke={PALETTE.middle} strokeWidth={1.8} />
            <text x={450} y={278} className="sub mono">
              hello.txt
            </text>
            <text x={450} y={302} className="lbl mono">
              hello
            </text>
            <text x={450} y={326} className="sub">
              5 bytes · mode 644
            </text>
            <FlowArrow d="M640 150 C700 200 700 230 620 250" kind="success" anim />
          </g>
        )}

        {showMkdir && !showTouch && (
          <Chip x={440} y={230} label="next: touch a file" width={190} mono />
        )}
      </Zone>

      <text x={40} y={420} className="cap" fill={PALETTE.muted} style={{ fontSize: 12 }}>
        mkdir makes a directory, touch makes an empty file, and the shell redirect writes its output into a file
      </text>
    </svg>
  );
}

export const createFile: ExhibitDef = {
  id: 'create-file',
  letter: 'B',
  title: 'Create it, then put something in it',
  caption: 'A simplified model. A real system writes through a filesystem driver and page cache.',
  textVersion:
    'In the left panel the student types mkdir -p demo, then touch hello.txt, then a redirect of the word hello into hello.txt. The right panel shows the new demo directory, the empty hello.txt file, and finally the file holding the word hello at five bytes with mode 644.',
  steps: [
    {
      id: 'empty',
      title: '1 · Nothing made yet',
      narration: 'The session starts with an empty home directory. Nothing exists until you create it.',
      witnesses: { 'You type': 'ls', 'The system sees': 'no demo directory yet' },
      highlight: ['session'],
    },
    {
      id: 'mkdir',
      title: '2 · mkdir creates the directory',
      narration: 'mkdir -p demo creates demo and any missing parents, then exits without printing anything.',
      witnesses: { 'You type': 'mkdir -p demo', 'The system sees': 'a new directory entry' },
      highlight: ['home'],
    },
    {
      id: 'touch',
      title: '3 · touch creates an empty file',
      narration: 'touch creates hello.txt if it does not exist. It has zero bytes and default permissions.',
      witnesses: { 'You type': 'touch hello.txt', 'The system sees': 'an empty inode' },
      highlight: ['home'],
    },
    {
      id: 'write',
      title: '4 · The redirect writes content',
      narration: 'echo writes to stdout; the > redirect sends that output into the file. cat reads it back.',
      witnesses: { 'You type': 'echo hello > hello.txt', 'The system sees': 'five bytes written to the file' },
      highlight: ['home'],
    },
  ],
  Stage,
};
