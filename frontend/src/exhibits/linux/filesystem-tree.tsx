import { Chip, ExhibitDefs, FileBox, FlowArrow, FolderBox, HatchBg, PALETTE, Zone } from '../primitives';
import type { ExhibitDef } from '../registry';

/**
 * Exhibit A — the MVP Linux lab's filesystem exhibit (§4.5, §5.3).
 * Zones: filesystem root (outer) → /home/student (middle) → /tmp + project (inner).
 */
function Stage({ stepIndex }: { stepIndex: number }) {
  const showHome = stepIndex >= 1;
  const showTmp = stepIndex >= 2;
  const showList = stepIndex >= 3;

  return (
    <svg viewBox="0 0 800 440" role="img" aria-label="The filesystem hierarchy, from root to the student home and tmp directories.">
      <ExhibitDefs />
      <HatchBg />

      <Zone x={20} y={20} w={760} h={400} label="filesystem root  /" color="outer">
        <Zone x={60} y={70} w={230} h={150} label="/home" color="middle" dim={!showHome} highlight={stepIndex === 1}>
          <FolderBox x={110} y={104} label="student" />
          {showHome && <Chip x={90} y={186} label="your home directory" width={170} mono />}
        </Zone>

        <Zone x={330} y={70} w={200} h={150} label="/tmp" color="inner" dim={!showTmp} highlight={stepIndex === 2}>
          {showTmp && <Chip x={352} y={150} label="scratch space" width={156} mono />}
        </Zone>

        {showList && (
          <g className="pop">
            <FolderBox x={590} y={80} label="etc" w={82} h={56} />
            <FolderBox x={590} y={150} label="usr" w={82} h={56} />
            <FolderBox x={590} y={220} label="var" w={82} h={56} />
          </g>
        )}

        {showHome && (
          <g className="pop">
            <FileBox x={110} y={250} label="notes" />
            <Chip x={200} y={270} label="pwd → /home/student" width={200} mono />
          </g>
        )}

        {stepIndex >= 2 && (
          <FlowArrow
            d="M300 230 C360 230 360 250 420 250"
            kind="success"
            anim={stepIndex === 2}
          />
        )}

        {stepIndex >= 3 && (
          <>
            <FlowArrow d="M480 200 C520 200 520 160 580 160" kind="ink" />
            <Chip x={480} y={320} label="ls -la shows every entry" width={220} mono />
          </>
        )}
      </Zone>

      <text x={40} y={420} className="cap" fill={PALETTE.muted} style={{ fontSize: 12 }}>
        The path you type is always relative to where you stand — absolute paths start at /
      </text>
    </svg>
  );
}

export const filesystemTree: ExhibitDef = {
  id: 'filesystem-tree',
  letter: 'A',
  title: 'Where files live: root → home → tmp',
  caption: 'A simplified model. A real system also has /proc, /sys and device nodes.',
  textVersion:
    'The filesystem starts at root, shown as a dashed outer zone. Inside it are /home, with the student home directory, /tmp for scratch space, and other top-level directories such as /etc, /usr and /var. pwd prints the absolute path of where you are standing; ls -la lists every entry, including hidden dotfiles.',
  steps: [
    {
      id: 'root',
      title: '1 · Everything hangs off /',
      narration: 'Root is the top of the tree. Every absolute path begins here, and the shell always has a current directory.',
      witnesses: { 'You type': 'pwd', 'The system sees': 'a path lookup from /' },
      highlight: ['root'],
    },
    {
      id: 'home',
      title: '2 · Your terminal starts in your home',
      narration: 'A new lab session opens in /home/student. That is your working directory until you cd somewhere else.',
      witnesses: { 'You type': 'ls', 'The system sees': 'entries in /home/student' },
      highlight: ['home'],
    },
    {
      id: 'tmp',
      title: '3 · cd /tmp moves you elsewhere',
      narration: 'cd changes the current directory. After cd /tmp, pwd answers /tmp and relative paths resolve from there.',
      witnesses: { 'You type': 'cd /tmp && pwd', 'The system sees': 'working directory → /tmp' },
      highlight: ['tmp'],
    },
    {
      id: 'list',
      title: '4 · ls lists what is here',
      narration: 'ls reads the directory you are standing in. With -la it also shows hidden dotfiles and permissions.',
      witnesses: { 'You type': 'ls -la', 'The system sees': 'a read of the current directory' },
      highlight: ['list'],
    },
  ],
  Stage,
};
