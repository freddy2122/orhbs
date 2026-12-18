export type FacilityType = 'CHU' | 'HZ' | 'CS' | 'DDS' | 'Privé' | 'Confessionnel'

export type HealthFacility = {
  id: string
  name: string
  type: FacilityType
  dept: string
  deptId: string
  commune: string
  address: string
  lat: number
  lng: number
  mapX: number
  mapY: number
  beds?: number
  staffTotal: number
  services: string[]
  openingHours: string
  phone?: string
  registryId?: string
  /** Structure en zone difficile d'accès (par sa zone sanitaire ou classée elle-même) */
  zoneDifficile?: boolean
  motifDifficulte?: string
}

export const FACILITY_TYPE_COLORS: Record<FacilityType, string> = {
  CHU: '#000000',
  HZ: '#006828',
  CS: '#FFBE00',
  DDS: '#64748B',
  'Privé': '#7C3AED',
  Confessionnel: '#0EA5E9',
}

export const FACILITY_TYPE_LABELS: Record<FacilityType, string> = {
  CHU: 'Centre hospitalier universitaire (national ou départemental)',
  HZ: 'Hôpital de zone',
  CS: 'Centre de santé (commune, arrondissement, UVS, dispensaire)',
  DDS: 'Direction départementale de la santé',
  'Privé': 'Établissement privé',
  Confessionnel: 'Établissement confessionnel / associatif',
}

/** Couleur du repère « zone difficile » (cartes et légendes). */
export const ZONE_DIFFICILE_COLOR = '#EA580C'

/** Structures sanitaires — alimentées par API cartographie publique */
export const HEALTH_FACILITIES: HealthFacility[] = []

export const FACILITY_TYPES = ['Tous', 'CHU', 'HZ', 'CS', 'DDS', 'Privé', 'Confessionnel'] as const

export function filterFacilities(
  facilities: HealthFacility[],
  type: (typeof FACILITY_TYPES)[number],
  dept: string,
  onlyZoneDifficile = false,
): HealthFacility[] {
  return facilities.filter((f) => {
    if (type !== 'Tous' && f.type !== type) return false
    if (dept !== 'Tous' && f.dept !== dept) return false
    if (onlyZoneDifficile && !f.zoneDifficile) return false
    return true
  })
}

export function getFacilityById(id: string): HealthFacility | undefined {
  return HEALTH_FACILITIES.find((f) => f.id === id)
}
