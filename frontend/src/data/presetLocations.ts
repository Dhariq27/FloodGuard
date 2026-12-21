export interface PresetLocation {
  name: string;
  area: string;
  lat: number;
  lon: number;
  note?: string;
}

export const CHENNAI_PRESETS: PresetLocation[] = [
  { name: 'Saidapet', area: 'Adyar Riverbank · Zone 10/13', lat: 13.0213, lon: 80.2231, note: 'High 2005 surveyed depth nearby' },
  { name: 'Kalaignar Nagar', area: 'North Chennai · Zone 1', lat: 13.1741, lon: 80.2968, note: 'Inside 2005 IRS flood extent' },
  { name: 'Velachery', area: 'Pallikaranai Edge · Zone 13', lat: 12.9815, lon: 80.2180, note: 'Known basin; model lacks DEM' },
  { name: 'Ambattur', area: 'Kosasthalaiyar Basin · Zone 7', lat: 13.1143, lon: 80.1548 },
  { name: 'Tambaram', area: 'Southern Suburb', lat: 12.9249, lon: 80.1000, note: '>5 km from 2005 depth points' },
  { name: 'Sathya Moorthy Nagar', area: 'North Chennai · Zone 4', lat: 13.1163, lon: 80.2673 },
  { name: 'T. Nagar', area: 'Central Chennai · Zone 10', lat: 13.0418, lon: 80.2341 },
  { name: 'Adyar', area: 'South Central · Zone 13', lat: 13.0012, lon: 80.2565 },
  { name: 'Meenambakkam', area: 'Airport Corridor · Zone 12', lat: 12.9876, lon: 80.1755 },
  { name: 'Sholinganallur', area: 'OMR IT Corridor · Zone 15', lat: 12.9010, lon: 80.2279 },
  { name: 'Perungudi', area: 'South Chennai · Zone 14', lat: 12.9654, lon: 80.2461 },
  { name: 'Anna Nagar', area: 'West Central · Zone 8', lat: 13.0850, lon: 80.2101 },
  { name: 'Madhavaram', area: 'North Chennai · Zone 3', lat: 13.1488, lon: 80.2306 },
  { name: 'Avadi', area: 'Tiruvallur Metro West', lat: 13.1067, lon: 80.0970 },
  { name: 'Pallavaram', area: 'Kancheepuram Metro South', lat: 12.9675, lon: 80.1491 },
  { name: 'Chengalpattu', area: 'Far South Edge', lat: 12.6819, lon: 79.9888, note: 'No nearby 2005 depth points' },
];
