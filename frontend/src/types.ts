export type Role = 'citizen' | 'officer' | 'admin'
export type ReportStatus = 'reported' | 'accepted' | 'in_progress' | 'resolved'

export interface User {
  id: string
  full_name: string
  email: string
  role: Role
}

export interface Report {
  id: string
  user_id: string
  officer_id: string | null
  disaster_type: string
  description: string
  severity: string
  status: ReportStatus
  has_photo: boolean
  latitude: number
  longitude: number
  created_at: string
}

export interface Shelter {
  id: string
  shelter_name: string
  address: string
  latitude: number
  longitude: number
  capacity: number
  available_capacity: number
  distance_km: number | null
}

export interface Alert {
  id: string
  title: string
  message: string
  created_at: string
}

export interface Analytics {
  by_status: Partial<Record<ReportStatus, number>>
  free_shelter_places: number
}
