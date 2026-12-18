import {
  MAP_REGION_CENTROIDS,
  MAP_REGIONS,
  type CommuneStats,
  type StaffBySector,
  type TerritoryStats,
} from '../constants/mapData'
import type { FacilityType, HealthFacility } from '../constants/facilitiesData'
import type {
  DepartementStatsRow,
  SecteursBlock,
  StructureStatsRow,
  TotalsBlock,
  ZoneStatsRow,
} from '../types/stats'

function toStaff(block: { medecins: number; infirmiers: number; sages_femmes: number }) {
  return { medecins: block.medecins, infirmiers: block.infirmiers, sagesFemmes: block.sages_femmes }
}

/** Répartition par secteur ; à défaut (ancienne API), tout est compté au public. */
function sectorsFrom(secteurs: SecteursBlock | undefined, totals: TotalsBlock | undefined): StaffBySector {
  if (secteurs) {
    return {
      public: toStaff(secteurs.public),
      prive: toStaff(secteurs.prive),
      confessionnel: toStaff(secteurs.confessionnel),
    }
  }
  return {
    public: toStaff(totals ?? { medecins: 0, infirmiers: 0, sages_femmes: 0 }),
    prive: { medecins: 0, infirmiers: 0, sagesFemmes: 0 },
    confessionnel: { medecins: 0, infirmiers: 0, sagesFemmes: 0 },
  }
}

function hashCode(value: string) {
  let hash = 0
  for (let i = 0; i < value.length; i += 1) {
    hash = (hash << 5) - hash + value.charCodeAt(i)
    hash |= 0
  }
  return hash
}

function mapFacilityType(type: string): FacilityType {
  if (type === 'CHU' || type === 'CNHU') return 'CHU'
  if (type === 'HZ') return 'HZ'
  if (type === 'DIRECTION') return 'DDS'
  if (type === 'PRIVE') return 'Privé'
  if (type === 'CONFESSIONNEL') return 'Confessionnel'
  return 'CS'
}

export function territoriesFromDepartementStats(rows: DepartementStatsRow[]): TerritoryStats[] {
  return MAP_REGIONS.map((region, index) => {
    const row = rows.find((r) => r.departement.code === region.id)
    return {
      id: region.id,
      name: row?.departement.nom ?? region.name,
      classification: 'public_aggregate' as const,
      population: row?.departement.population ?? 0,
      nationalRank: row?.rang ?? index + 1,
      sectors: sectorsFrom(row?.secteurs, row?.totals),
      path: region.path,
      communes: [],
    }
  })
}

export function facilitiesFromStructureStats(rows: StructureStatsRow[]): HealthFacility[] {
  return rows.map((row) => {
    const centroid = MAP_REGION_CENTROIDS[row.departement.code] ?? { x: 160, y: 170 }
    const hash = hashCode(row.structure.code)
    return {
      id: row.structure.code,
      name: row.structure.nom,
      type: mapFacilityType(row.structure.type_structure),
      dept: row.departement.nom,
      deptId: row.departement.code,
      commune: row.zone?.nom ?? row.departement.nom,
      address: row.structure.type_structure_label,
      lat: 0,
      lng: 0,
      mapX: centroid.x + (hash % 21) - 10,
      mapY: centroid.y + ((hash >> 4) % 21) - 10,
      staffTotal: row.effectif_total,
      services: [
        `${row.medecins} médecins`,
        `${row.infirmiers} infirmiers`,
        `${row.sages_femmes} sages-femmes`,
      ],
      openingHours: '',
      zoneDifficile: row.structure.zone_difficile ?? row.zone?.zone_difficile ?? false,
      motifDifficulte: row.structure.motif_difficulte || row.zone?.motif_difficulte || '',
    }
  })
}

export function zonesToCommunes(zones: ZoneStatsRow[]): CommuneStats[] {
  return zones.map((z) => ({
    id: z.zone.code,
    name: z.zone.nom,
    classification: 'public_aggregate' as const,
    population: z.zone.population ?? 0,
    sectors: sectorsFrom(z.secteurs, z.totals),
    zoneDifficile: z.zone.zone_difficile ?? false,
    motifDifficulte: z.zone.motif_difficulte ?? '',
    communes: z.zone.communes ?? [],
  }))
}
