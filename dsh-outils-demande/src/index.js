// dsh-outils-demande — outils a la demande pour DeepSeek Harness 0.2.2.
//
// Pourquoi (21/12/2026) : chaque requete envoyait ~91 descriptions d'outils
// (~19 000 jetons, 55 % de la requete) alors que ~15 outils font 99 % du travail
// (analyse de 85 sessions). Ce greffon cache les outils rares et donne au modele
// un seul outil, `activer_outils`, pour les rallumer lui-meme quand il en a besoin.
//
// Inspire de github.com/studyzy/dsh-lazy-tools (commit da70327), qui ne marche
// plus en 0.2.2 : le waterfall `system-prompt/assemble` ne recoit plus la liste
// des outils. Ici on passe par l'API prevue : `agent.ctx.tools.restrict({deny})`.
// Retirer une restriction = ajout d'outil, que la route DeepSeek transmet en
// « tool_addition » sans casser le cache de prefixe.
//
// Securite : aucun reseau, aucun processus, aucun fichier ecrit. En cas d'erreur,
// on laisse l'outil visible (echec « ouvert ») : on ne casse jamais une requete.
import Schema from '@deepseek-ai/schemastery'
import { defineTool } from '@deepseek-ai/dsh-tools'

export const name = 'dsh-outils-demande'
export const inject = ['agents', 'tools']

// Outils toujours visibles : les plus utilises sur 85 sessions (21/12/2026).
const GARDER_DEFAUT = [
  'pwsh', 'read', 'write', 'edit', 'glob', 'grep',
  'web_fetch', 'web_search', 'read_image',
  'job_output', 'job_kill', 'job_list',
  'ask_user_question', 'present', 'todo_write', 'skill',
  'nacer_parler', 'nacer_memoire_resume', 'nacer_memoire_ajouter',
]

export const Config = Schema.object({
  actif: Schema.boolean().default(true),
  garder: Schema.array(Schema.string()).default(GARDER_DEFAUT),
})

const OUTIL = 'activer_outils'

const SORTIE = {
  schema: { type: 'string' },
  render: (_args, value) => [{ type: 'text', text: value }],
}

function messageErreur(e) {
  return e instanceof Error ? e.message : String(e)
}

// Catalogue compact et STABLE (ne change pas a l'activation, pour garder le cache).
// Regroupe les familles : mcp__serveur__*, puis prefixe commun (eac_, video_...).
function construireCatalogue(schemas) {
  const familles = new Map()
  const seuls = []
  for (const s of schemas) {
    const n = s.name
    let cle
    const mcp = /^mcp__([^_]+(?:_[^_]+)*?)__(.+)$/.exec(n)
    if (mcp) cle = `mcp__${mcp[1]}__`
    else if (n.includes('_')) cle = n.slice(0, n.indexOf('_') + 1)
    if (cle) {
      if (!familles.has(cle)) familles.set(cle, [])
      familles.get(cle).push(s)
    } else seuls.push(s)
  }
  const lignes = []
  for (const [cle, membres] of familles) {
    if (membres.length < 3) { seuls.push(...membres); continue }
    const resume = (membres[0].description || '').split(/[.\n]/)[0].slice(0, 70)
    // Pour les outils MCP « windows_computer_use_click », garder juste « click ».
    let suffixes = membres.map((m) => m.name.slice(cle.length))
    const commun = prefixeCommun(suffixes)
    if (commun.length > 3) suffixes = suffixes.map((x) => x.slice(commun.length))
    lignes.push(`- ${cle}${commun}{${suffixes.join(',')}} — ${resume}`)
  }
  for (const s of seuls) {
    lignes.push(`- ${s.name} — ${(s.description || '').split(/[.\n]/)[0].slice(0, 80)}`)
  }
  return lignes.join('\n')
}

function prefixeCommun(liste) {
  if (liste.length === 0) return ''
  let p = liste[0]
  for (const x of liste) while (!x.startsWith(p)) p = p.slice(0, -1)
  return p.slice(0, p.lastIndexOf('_') + 1)
}

export function apply(ctx, config) {
  if (!config.actif) return
  const garder = new Set([...config.garder, OUTIL])
  const etats = new Map() // agent -> { caches: Map<nom, disposer>, actives: Set, retirer }

  function cacher(agent, etat, schemas) {
    for (const s of schemas) {
      const nom = s.name
      if (garder.has(nom) || etat.caches.has(nom) || etat.actives.has(nom)) continue
      try {
        etat.caches.set(nom, agent.ctx.tools.restrict({ deny: [nom] }))
        etat.schemas.set(nom, s)
      } catch {
        // Outil propre a l'agent ou non restreignable : on le laisse visible.
      }
    }
  }

  function installer(agent) {
    if (etats.has(agent)) return
    const etat = { caches: new Map(), schemas: new Map(), actives: new Set(), catalogue: '', retirer: undefined }
    etats.set(agent, etat)
    try {
      const visibles = ctx.tools.schemas(agent).filter((s) => !garder.has(s.name))
      etat.catalogue = construireCatalogue(visibles)
      etat.retirer = agent.ctx.tools.register(defineTool({
        name: OUTIL,
        description:
          "Active des outils supplementaires, caches pour economiser des jetons. " +
          "Appelle-le quand la tache demande une capacite absente de tes outils visibles " +
          "(piloter Windows, video, design, taches planifiees, sous-agents, objectifs...). " +
          "Donne les noms exacts du catalogue ; ils seront utilisables a l'etape suivante. " +
          "Sans argument, renvoie le catalogue.\nCatalogue :\n" + etat.catalogue,
        parameters: {
          noms: {
            type: 'array',
            items: { type: 'string' },
            description: 'Noms exacts des outils a activer, ou un prefixe se terminant par * (ex. "mcp__wincu__*").',
          },
        },
        output: SORTIE,
        async execute(args) {
          const demandes = Array.isArray(args.noms) ? args.noms : []
          if (demandes.length === 0) {
            const caches = [...etat.caches.keys()].map((n) => etat.schemas.get(n)).filter(Boolean)
            return `Outils caches disponibles :\n${construireCatalogue(caches)}`
          }
          const actives = [], inconnus = []
          for (const d of demandes) {
            const cibles = d.endsWith('*')
              ? [...etat.caches.keys()].filter((n) => n.startsWith(d.slice(0, -1)))
              : (etat.caches.has(d) ? [d] : [])
            if (cibles.length === 0) {
              if (etat.actives.has(d)) actives.push(`${d} (deja actif)`)
              else inconnus.push(d)
              continue
            }
            for (const n of cibles) {
              try { etat.caches.get(n)() } catch { /* deja leve */ }
              etat.caches.delete(n)
              etat.actives.add(n)
              actives.push(n)
            }
          }
          let r = actives.length ? `Actives (utilisables a l'etape suivante) : ${actives.join(', ')}` : 'Aucun outil active.'
          if (inconnus.length) r += `\nInconnus : ${inconnus.join(', ')} — appelle ${OUTIL} sans argument pour le catalogue.`
          return r
        },
      }))
      cacher(agent, etat, visibles)
    } catch (e) {
      ctx.logger.warn(`outils-demande : installation echouee (${messageErreur(e)}) ; tous les outils restent visibles`)
      desinstaller(agent)
    }
  }

  function desinstaller(agent) {
    const etat = etats.get(agent)
    if (!etat) return
    etats.delete(agent)
    for (const d of etat.caches.values()) { try { d() } catch { /* rien */ } }
    try { etat.retirer?.() } catch { /* rien */ }
  }

  ctx.on('agent/created', ({ agent }) => installer(agent))
  ctx.on('agent/disposed', ({ agent }) => desinstaller(agent))
  // Outils montes plus tard (preset, serveur MCP) : on les cache aussi.
  ctx.on('tools/change', () => {
    for (const [agent, etat] of etats) {
      try {
        cacher(agent, etat, ctx.tools.schemas(agent))
      } catch (e) {
        ctx.logger.warn(`outils-demande : mise a jour echouee (${messageErreur(e)})`)
      }
    }
  })
  for (const agent of ctx.agents.list()) installer(agent)
  ctx.effect(() => () => { for (const a of [...etats.keys()]) desinstaller(a) }, 'outils-demande')
}
