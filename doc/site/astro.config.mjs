import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

function remarkMermaid() {
  const escapeHtml = (str) =>
    str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  const walk = (node) => {
    if (!node || !Array.isArray(node.children)) return;
    for (let i = 0; i < node.children.length; i++) {
      const child = node.children[i];
      if (child.type === 'code' && child.lang === 'mermaid') {
        node.children[i] = {
          type: 'html',
          value: `<pre class="mermaid">${escapeHtml(child.value)}</pre>`,
        };
      } else {
        walk(child);
      }
    }
  };

  return (tree) => walk(tree);
}

export default defineConfig({
  site: 'https://crabe-corp.github.io',
  base: '/AREA',
  markdown: {
    remarkPlugins: [remarkMermaid],
  },
  integrations: [
    starlight({
      title: 'AREA — Mercury',
      description:
        'Open-source IFTTT/Zapier-style automation platform by Crabe-Corp. FastAPI, Redis async worker, pluggable connectors, React Web & Flutter Android.',
      logo: {
        src: './src/assets/logo.svg',
        alt: 'AREA Mercury',
      },
      favicon: '/favicon.svg',
      social: {
        github: 'https://github.com/Crabe-Corp/AREA',
      },
      customCss: ['./src/styles/custom.css'],
      head: [
        {
          tag: 'script',
          attrs: { type: 'module' },
          content: `
            const blocks = document.querySelectorAll('pre.mermaid');
            if (blocks.length) {
              const { default: mermaid } = await import('https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs');
              mermaid.initialize({ startOnLoad: false, theme: 'neutral', fontFamily: 'inherit' });
              await mermaid.run({ nodes: blocks });

              const dialog = document.createElement('dialog');
              dialog.id = 'mermaid-lightbox';
              dialog.innerHTML = \`
                <div class="mermaid-lb-header">
                  <span>Diagram viewer (Esc to close)</span>
                  <div class="mermaid-lb-actions">
                    <button type="button" data-zoom="out" aria-label="Zoom out">-</button>
                    <button type="button" data-zoom="reset" aria-label="Reset zoom">100%</button>
                    <button type="button" data-zoom="in" aria-label="Zoom in">+</button>
                    <button type="button" data-close aria-label="Close">×</button>
                  </div>
                </div>
                <div class="mermaid-lb-body"></div>
              \`;
              document.body.appendChild(dialog);

              const body = dialog.querySelector('.mermaid-lb-body');
              const resetBtn = dialog.querySelector('[data-zoom="reset"]');
              let scale = 1;
              const applyScale = () => {
                const svg = body?.querySelector('svg');
                if (svg) svg.style.transform = \`scale(\${scale})\`;
                if (resetBtn) resetBtn.textContent = \`\${Math.round(scale * 100)}%\`;
              };

              dialog.addEventListener('click', (e) => {
                if (e.target === dialog) dialog.close();
              });
              dialog.querySelector('[data-close]')?.addEventListener('click', () => dialog.close());
              dialog.querySelector('[data-zoom="in"]')?.addEventListener('click', () => {
                scale = Math.min(3, +(scale + 0.25).toFixed(2));
                applyScale();
              });
              dialog.querySelector('[data-zoom="out"]')?.addEventListener('click', () => {
                scale = Math.max(0.5, +(scale - 0.25).toFixed(2));
                applyScale();
              });
              resetBtn?.addEventListener('click', () => {
                scale = 1;
                applyScale();
              });

              for (const block of blocks) {
                block.setAttribute('tabindex', '0');
                block.setAttribute('role', 'button');
                block.setAttribute('title', 'Click to enlarge diagram');
                const open = () => {
                  const svg = block.querySelector('svg');
                  if (!svg || !body) return;
                  const clone = svg.cloneNode(true);
                  clone.removeAttribute('style');
                  clone.style.width = '100%';
                  clone.style.minWidth = '720px';
                  clone.style.height = 'auto';
                  body.replaceChildren(clone);
                  scale = 1;
                  applyScale();
                  dialog.showModal();
                };
                block.addEventListener('click', open);
                block.addEventListener('keydown', (e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    open();
                  }
                });
              }
            }
          `,
        },
      ],
      sidebar: [
        {
          label: 'Start Here',
          items: [
            { label: 'Quick Start & Docker', slug: 'start/installation' },
            { label: 'Configuration (.env)', slug: 'start/configuration' },
          ],
        },
        {
          label: 'Architecture',
          items: [
            { label: 'System Overview', slug: 'architecture/overview' },
            { label: 'Workflow Engine & Async Worker', slug: 'architecture/workflow-engine' },
            { label: 'Hooks & Webhooks', slug: 'architecture/hooks' },
          ],
        },
        {
          label: 'Credentials',
          items: [
            { label: 'Overview', slug: 'credentials/overview' },
            { label: 'GitHub', slug: 'credentials/github' },
            { label: 'Discord', slug: 'credentials/discord' },
            { label: 'Jenkins', slug: 'credentials/jenkins' },
            { label: 'AI (LLM)', slug: 'credentials/ai' },
            { label: 'Google Workspace', slug: 'credentials/google' },
            { label: 'Notion', slug: 'credentials/notion' },
          ],
        },
        {
          label: 'Guides',
          items: [
            { label: 'Add a Service Connector', slug: 'guides/connectors' },
            { label: 'API & /about.json Reference', slug: 'guides/api-reference' },
          ],
        },
        {
          label: 'Project & Security',
          items: [
            { label: 'Milestones & Catalog', slug: 'project/milestones' },
            { label: 'Security & Threat Model', slug: 'project/security' },
          ],
        },
      ],
    }),
  ],
});
