import { Link } from 'react-router-dom';
import { Icon } from '../components/Icon';
import { ModuleLogo } from '../components/ModuleLogo';
import './home.css';

const MODULES = [
  {
    name: 'linux',
    slug: 'linux',
    title: 'Linux labs',
    blurb: 'Files, permissions, users, logging — real shells on a real kernel.',
    count: 10,
    image: '/labs/linux/linux-mastering-linux-file-system-navigation/images/animated/step-1-introduction.svg',
  },
  {
    name: 'docker',
    slug: 'basic-docker-concepts',
    title: 'Basic Docker Concepts',
    blurb: 'Containers, lifecycle and restart policies — real Docker in your terminal.',
    count: 5,
    image: '/labs/docker/docker-the-lifecycle-of-a-container/images/animated/step-1-introduction.svg',
  },
  {
    name: 'docker',
    slug: 'docker-compose',
    title: 'Docker Compose',
    blurb: 'Multi-container apps with compose files, networks and volumes.',
    count: 2,
    image: '/labs/docker/docker-introduction-to-docker-compose/images/animated/step-1-introduction.svg',
  },
  {
    name: 'kubernetes',
    slug: 'kubernetes',
    title: 'Kubernetes labs',
    blurb: 'Pods, deployments and cluster workflows you can click through.',
    count: 1,
    image: '/labs/kubernetes/create-and-execute-commands-in-a-pod/images/pod-house.svg',
  },
  {
    name: 'aws',
    slug: 'aws',
    title: 'AWS EKS labs',
    blurb: 'Cluster setup and app deployment, step by step with live evidence.',
    count: 8,
    image: '/labs/aws/aws-creating-an-eks-cluster-and-node-group-using/images/animated/vpc-map.svg',
  },
];

const FEATURES = [
  {
    icon: 'terminal',
    title: 'Real environment, not a simulator',
    body: 'Each lab boots an isolated container in seconds. Type commands in a live shell and the checks read the real filesystem.',
  },
  {
    icon: 'check',
    title: 'Checks that cannot be faked',
    body: 'A step passes only when the machine verifies it. The assistant can explain, hint and debug — it can never mark you done.',
  },
  {
    icon: 'play',
    title: 'Guided, data-driven steps',
    body: 'Every instruction, command, quiz and diagram comes from the lab spec, so the guide and the environment never drift apart.',
  },
  {
    icon: 'lock',
    title: 'Locked-down by default',
    body: 'Read-only rootfs, no Docker socket, no published ports, capability drop ALL and one session at a time.',
  },
  {
    icon: 'clock',
    title: 'Resumable sessions',
    body: 'Reconnect and you land back in the same shell, with your files and your progress where you left them.',
  },
  {
    icon: 'panel',
    title: 'Progress you can prove',
    body: 'Step status, check evidence and a report you can show after finishing a lab.',
  },
];

/** Public landing page: what this is, what it does, and how to start. */
export function HomePage() {
  return (
    <div className="home">
      <header className="home-top">
        <Link to="/" className="home-brand" aria-label="Puku Labs home">
          <span className="home-brand-mark" aria-hidden="true">
            P
          </span>
          <span>
            Puku <span className="brand-word-dim">Labs</span>
          </span>
        </Link>
        <nav className="home-nav" aria-label="Sections">
          <a href="#features">Features</a>
          <a href="#modules">Modules</a>
          <a href="#how">How it works</a>
        </nav>
        <div className="home-cta">
          <Link className="btn btn-ghost" to="/login">
            Sign in
          </Link>
          <Link className="btn btn-primary" to="/app/lab-groups">
            Start a lab
          </Link>
        </div>
      </header>

      <main>
        <section className="home-hero">
          <div className="home-hero-copy">
            <span className="hero-eyebrow">Interactive learning</span>
            <h1>
              Learn DevOps by <em>doing it</em>, in a real terminal.
            </h1>
            <p>
              Puku Labs turns documentation into hands-on labs. Pick a module, activate an isolated
              container, follow the guide and prove every step against the live machine.
            </p>
            <div className="home-hero-actions">
              <Link className="btn btn-primary" to="/app/lab-groups">
                <Icon name="play" size={14} />
                Browse labs
              </Link>
              <a className="btn" href="#how">
                See how it works
              </a>
            </div>
            <dl className="home-stats">
              <div>
                <dt>Labs</dt>
                <dd>26</dd>
              </div>
              <div>
                <dt>Modules</dt>
                <dd>5</dd>
              </div>
              <div>
                <dt>Verified checks</dt>
                <dd>60+</dd>
              </div>
              <div>
                <dt>Boot time</dt>
                <dd>&lt; 1s</dd>
              </div>
            </dl>
          </div>

          <div className="home-hero-visual">
            <figure className="home-hero-art">
              <img
                src="/labs/linux/linux-files-and-directories/images/animated/step-1-step-1-where-am-i-pwd-cd-and-ls.svg"
                alt="Animated diagram of a Linux filesystem tree used in the navigation lab"
                loading="eager"
              />
              <figcaption>Inside the Linux filesystem lab: every step ships a live diagram.</figcaption>
            </figure>
            <div className="hero-term" aria-hidden="true">
              <div className="hero-term-head">
                <span className="ht-dot ht-red" />
                <span className="ht-dot ht-yellow" />
                <span className="ht-dot ht-green" />
                <span className="hero-term-title">Terminal — linux-basic</span>
              </div>
              <div className="hero-term-body">
                <p>
                  <span className="ht-prompt">student@lab:~$</span> <span className="ht-cmd">docker ps</span>
                </p>
                <p className="ht-out">my-nginx&nbsp;&nbsp;nginx&nbsp;&nbsp;Up 5 seconds</p>
                <p>
                  <span className="ht-prompt">student@lab:~$</span> <span className="ht-cmd">mkdir -p ~/code/lab</span>
                </p>
                <p className="ht-ok">✓ Step verified against the real machine</p>
              </div>
            </div>
            <div className="hero-badge">
              <span className="dot dot-success" /> Real checks, no faking
            </div>
          </div>
        </section>

        <section className="home-section" id="features">
          <h2>What makes it work</h2>
          <p className="home-section-sub">
            A thin guide on top of a real machine, with the checks kept honest.
          </p>
          <div className="home-feature-grid">
            {FEATURES.map((f) => (
              <article className="home-feature" key={f.title}>
                <span className="home-feature-icon">
                  <Icon name={f.icon} size={16} />
                </span>
                <h3>{f.title}</h3>
                <p>{f.body}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="home-section" id="modules">
          <h2>Modules</h2>
          <p className="home-section-sub">Start where you are, then go deeper.</p>
          <div className="home-module-grid">
            {MODULES.map((m) => (
              <Link className="home-module" key={m.slug} to={`/app/lab-groups/puku-lab-test/${m.slug}?state=grid`}>
                <span className="home-module-banner">
                  <img src={m.image} alt="" loading="lazy" />
                </span>
                <span className="home-module-body">
                  <ModuleLogo name={m.name} size={26} />
                  <span>
                    <h3>{m.title}</h3>
                    <p>{m.blurb}</p>
                    <span className="chip">{m.count} labs</span>
                  </span>
                </span>
              </Link>
            ))}
          </div>
        </section>

        <section className="home-section" id="how">
          <h2>How a lab runs</h2>
          <div className="home-flow">
            <figure>
              <img
                src="/labs/docker/docker-automatic-restart-of-docker-containers/images/animated/step-3-exponential-backoff-strategy.svg"
                alt="Diagram of a container restart policy with exponential backoff"
                loading="lazy"
              />
              <figcaption>Docker restart policies lab — a scenario diagram beside every step.</figcaption>
            </figure>
            <ol className="home-steps">
              <li>
                <strong>Pick a lab.</strong> The guide lists the goal, the steps and the checks
                before you start.
              </li>
              <li>
                <strong>Activate the environment.</strong> A locked-down container starts for you
                only, with a live terminal attached.
              </li>
              <li>
                <strong>Do the work.</strong> Type commands, copy from the guide, and let the
                assistant explain errors.
              </li>
              <li>
                <strong>Verify.</strong> Checks run inside the container. Green means the machine
                agrees with you.
              </li>
            </ol>
          </div>
        </section>
      </main>

      <footer className="home-foot">
        <span>Puku Labs — interactive learning hub</span>
        <span className="spacer" />
        <Link to="/app/lab-groups/puku-lab-test/linux?state=grid">Linux</Link>
        <Link to="/app/lab-groups/puku-lab-test/basic-docker-concepts?state=grid">Docker Basics</Link>
        <Link to="/app/lab-groups/puku-lab-test/docker-compose?state=grid">Docker Compose</Link>
        <Link to="/app/lab-groups/puku-lab-test/kubernetes?state=grid">Kubernetes</Link>
        <Link to="/app/lab-groups/puku-lab-test/aws?state=grid">AWS</Link>
        <Link to="/login">Sign in</Link>
        <Link to="/app/lab-groups">Lab groups</Link>
      </footer>
    </div>
  );
}
