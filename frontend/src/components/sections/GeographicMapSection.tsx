import { useEffect, useMemo, useState } from 'react'
import { ChevronDown, MapPin } from 'lucide-react'
import { EmptyState } from '../ui/EmptyState'
import { Spinner } from '../ui/Spinner'
import { SectionHeader } from '../ui/SectionHeader'
import { MAP_REGIONS } from '../../constants/mapData'
import { territoriesFromDepartementStats } from '../../lib/map-from-stats'
import { fetchPublicDepartementStats } from '../../lib/public-api'
import type { DepartementStatsRow, TotalsBlock } from '../../types/stats'

const AUTRES_CORPS: { key: keyof TotalsBlock; label: string }[] = [
  { key: 'pharmaciens', label: 'Pharmaciens' },
  { key: 'techniciens_laboratoire', label: 'Techniciens de laboratoire' },
  { key: 'techniciens_imagerie', label: 'Techniciens imagerie médicale' },
  { key: 'agents_sante_communautaire', label: 'Agents de santé communautaire' },
  { key: 'chirurgiens_dentistes', label: 'Chirurgiens-dentistes' },
  { key: 'kinesitherapeutes', label: 'Kinésithérapeutes' },
  { key: 'autres_paramedicaux', label: 'Autres paramédicaux' },
  { key: 'administratifs', label: 'Personnel administratif' },
  { key: 'agents_entretien', label: "Agents d'entretien" },
  { key: 'autre_personnel', label: 'Autre personnel' },
]

export function GeographicMapSection() {
  const [rows, setRows] = useState<DepartementStatsRow[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedId, setSelectedId] = useState('atlantique')
  const [showAllCorps, setShowAllCorps] = useState(false)

  useEffect(() => {
    fetchPublicDepartementStats()
      .then((data) => setRows(data.departements))
      .catch(() => setRows([]))
      .finally(() => setLoading(false))
  }, [])

  const territories = useMemo(() => territoriesFromDepartementStats(rows), [rows])
  const selected = territories.find((d) => d.id === selectedId) ?? territories[0]
  const selectedRow = rows.find((r) => r.departement.code === selectedId) ?? rows[0]
  const hasData = rows.some((d) => d.totals.effectif_total > 0)

  useEffect(() => {
    setShowAllCorps(false)
  }, [selectedId])

  return (
    <section className="bg-white py-14 sm:py-16 lg:py-20" id="carte">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <SectionHeader
          label="Cartographie"
          title="Répartition géographique des RHS du Bénin"
          description="Explorez la répartition des ressources humaines en santé par département. Cliquez sur un département pour consulter les données agrégées."
        />

        {loading ? (
          <div className="flex justify-center py-10">
            <Spinner className="h-8 w-8 text-health-green" />
          </div>
        ) : !hasData ? (
          <EmptyState
            title="Aucune donnée cartographique"
            description="Les données de répartition géographique des ressources humaines en santé seront affichées ici après consolidation et validation nationale."
            icon={MapPin}
          />
        ) : (
          <div className="grid gap-8 lg:grid-cols-5 lg:gap-10">
            <div className="rounded-xl border border-[#e8ecf0] bg-light-gray/30 p-4 sm:p-6 lg:col-span-3">
              <svg
                viewBox="0 0 320 340"
                className="mx-auto w-full max-w-md"
                role="img"
                aria-label="Carte interactive des départements du Bénin"
              >
                {MAP_REGIONS.map((region) => {
                  const isSelected = region.id === selectedId
                  return (
                    <g key={region.id}>
                      <path
                        d={region.path}
                        fill={isSelected ? '#006828' : '#000000'}
                        fillOpacity={isSelected ? 1 : 0.65}
                        stroke="#ffffff"
                        strokeWidth="2"
                        className="cursor-pointer transition-all duration-200 hover:fill-opacity-90"
                        onClick={() => setSelectedId(region.id)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' || e.key === ' ') {
                            setSelectedId(region.id)
                          }
                        }}
                        tabIndex={0}
                        role="button"
                        aria-label={`Département ${region.name}`}
                        aria-pressed={isSelected}
                      />
                    </g>
                  )
                })}
              </svg>
              <p className="mt-4 text-center text-xs text-dark-text/50">
                Carte simplifiée — données agrégées par département
              </p>
            </div>

            <div className="flex flex-col justify-center lg:col-span-2">
              <div className="rounded-xl border border-health-green/20 bg-health-green/5 p-6 sm:p-8">
                <div className="mb-4 flex items-center gap-2">
                  <MapPin className="h-5 w-5 text-health-green" aria-hidden="true" />
                  <h3 className="text-xl font-semibold text-institutional-black">
                    {selected?.name ?? '—'}
                  </h3>
                </div>
                <dl className="space-y-4">
                  <div className="flex items-center justify-between border-b border-[#e8ecf0] pb-3">
                    <dt className="text-sm text-dark-text/70">Médecins</dt>
                    <dd className="text-lg font-semibold text-institutional-black">
                      {(selected?.sectors.public.medecins ?? 0).toLocaleString('fr-FR')}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between border-b border-[#e8ecf0] pb-3">
                    <dt className="text-sm text-dark-text/70">Infirmiers</dt>
                    <dd className="text-lg font-semibold text-institutional-black">
                      {(selected?.sectors.public.infirmiers ?? 0).toLocaleString('fr-FR')}
                    </dd>
                  </div>
                  <div className={showAllCorps ? 'flex items-center justify-between border-b border-[#e8ecf0] pb-3' : 'flex items-center justify-between'}>
                    <dt className="text-sm text-dark-text/70">Sages-femmes</dt>
                    <dd className="text-lg font-semibold text-institutional-black">
                      {(selected?.sectors.public.sagesFemmes ?? 0).toLocaleString('fr-FR')}
                    </dd>
                  </div>

                  {showAllCorps && (
                    <div className="grid grid-cols-1 gap-x-6 gap-y-2.5 pt-1 sm:grid-cols-2">
                      {AUTRES_CORPS.map(({ key, label }) => (
                        <div key={key} className="flex items-center justify-between">
                          <dt className="text-xs text-dark-text/60">{label}</dt>
                          <dd className="text-sm font-semibold text-institutional-black">
                            {(selectedRow?.totals[key] ?? 0).toLocaleString('fr-FR')}
                          </dd>
                        </div>
                      ))}
                    </div>
                  )}
                </dl>

                <button
                  type="button"
                  onClick={() => setShowAllCorps((v) => !v)}
                  className="mt-4 flex items-center gap-1.5 text-sm font-medium text-health-green hover:underline"
                  aria-expanded={showAllCorps}
                >
                  <ChevronDown
                    className={`h-4 w-4 transition-transform ${showAllCorps ? 'rotate-180' : ''}`}
                    aria-hidden="true"
                  />
                  {showAllCorps ? 'Réduire' : `Voir tous les corps (+${AUTRES_CORPS.length})`}
                </button>

                <p className="mt-4 text-xs text-dark-text/50">
                  Données agrégées — aucune information nominative
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
