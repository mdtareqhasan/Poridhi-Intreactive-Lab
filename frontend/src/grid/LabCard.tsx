import { Link } from 'react-router-dom';
import type { LabSummary } from '../api/types';
import { ModuleLogo, logoKey } from '../components/ModuleLogo';

interface Props {
  lab: LabSummary;
  index: number;
  isNext: boolean;
  delayMs: number;
}

/** Lab card (§2.4) with S7a banner delta (logo + wordmark). Spotlight follows the cursor. */
export function LabCard({ lab, index, isNext, delayMs }: Props) {
  const number = String(index + 1).padStart(2, '0');

  function trackSpotlight(event: React.MouseEvent<HTMLElement>) {
    const el = event.currentTarget;
    const rect = el.getBoundingClientRect();
    el.style.setProperty('--mx', `${event.clientX - rect.left}px`);
    el.style.setProperty('--my', `${event.clientY - rect.top}px`);
  }

  return (
    <article className="lab-card rise" style={{ animationDelay: `${delayMs}ms` }} onMouseMove={trackSpotlight}>
      <div className="lab-banner">
        <span className="banner-left">{isNext ? `${number} · NEXT` : number}</span>
        <span className="banner-right">{lab.durationMin} min</span>
        <ModuleLogo
          name={logoKey(lab.category, lab.module, lab.title)}
          alt={`${lab.title} logo`}
          size={30}
          className="banner-logo"
        />
        <span className="wordmark">{lab.wordmark}</span>
      </div>

      <div className="lab-body">
        <div className="lab-title-row">
          <h3 className="lab-title">
            <ModuleLogo
              name={logoKey(lab.category, lab.module, lab.title)}
              size={15}
              className="title-logo"
            />
            <span>{lab.title}</span>
          </h3>
          <span className="chip chip-success">{lab.level}</span>
        </div>

        <dl className="lab-stats">
          <div>
            <dt>Steps</dt>
            <dd>{lab.steps}</dd>
          </div>
          <div>
            <dt>Lab time</dt>
            <dd>{lab.durationMin}m</dd>
          </div>
          <div>
            <dt>Category</dt>
            <dd className="with-logo">
              <ModuleLogo name={lab.category} size={13} className="title-logo" />
              {lab.category}
            </dd>
          </div>
        </dl>

        <div className="lab-actions">
          <Link className="btn" to={`/app/labs/${lab.id}`}>
            Details
          </Link>
          <Link className={isNext ? 'btn btn-primary sheen' : 'btn'} to={`/lab/${lab.id}`}>
            Start lab
          </Link>
        </div>
      </div>
    </article>
  );
}
