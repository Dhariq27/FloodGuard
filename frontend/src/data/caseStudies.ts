export interface CaseStudy {
  id: string;
  name: string;
  location: string;
  dateLabel: string;
  category: 'Major Event' | 'Neighborhood Hotspot';
  lat: number;
  lon: number;
  image: string;
  imageCaption: string;
  reportedRainfall: string;
  suggestedRainfallMm: number;
  cause: string;
  impactSummary: string;
  sourceLabel: string;
  sourceUrl: string;
  secondarySourceLabel?: string;
  secondarySourceUrl?: string;
}

export const CASE_STUDIES: CaseStudy[] = [
  {
    id: 'chennai-2015',
    name: '2015 Chennai Floods',
    location: 'Greater Chennai Metro & Chembarambakkam–Adyar Corridor',
    dateLabel: 'November – December 2015 (Peak: Dec 1, 2015)',
    category: 'Major Event',
    lat: 13.0213,
    lon: 80.2231,
    image: '/images/hero-chennai-flood.jpg',
    imageCaption: 'Illustrative aerial visual of monsoon-flooded Chennai (source photo archive linked below).',
    reportedRainfall: '494.2 mm in 24h at Tambaram; 475.0 mm at Chembarambakkam (Dec 1, 2015, SRG/IMD records)',
    suggestedRainfallMm: 494.2,
    cause:
      'Stationary northeast monsoon cloud bands produced extreme 24-hour downpours across north coastal Tamil Nadu, overwhelming catchment lakes and triggering heavy surplus discharge from Chembarambakkam Lake into the Adyar River.',
    impactSummary:
      'Widespread inundation across core Chennai and southern suburbs severed road, rail, and airport operations and submerged residential neighborhoods along river floodplains and former tank beds.',
    sourceLabel: 'World Weather Attribution / IMD Analysis',
    sourceUrl: 'https://www.worldweatherattribution.org/chennai-floods-december-2015/',
    secondarySourceLabel: 'Wikimedia Commons (2015 Archive Photos)',
    secondarySourceUrl:
      'https://commons.wikimedia.org/wiki/File:2015_South_Indian_flood_Chennai_taken_by_Indian_Air_Force_helicopters.jpg',
  },
  {
    id: 'chennai-2021',
    name: '2021 Chennai Floods',
    location: 'Core Chennai (Nungambakkam, DGP Office, Kolathur, T. Nagar)',
    dateLabel: 'November 2021 (Peak: Nov 6–8, 2021)',
    category: 'Major Event',
    lat: 13.0667,
    lon: 80.2500,
    image: '/images/case-monsoon-street.jpg',
    imageCaption: 'Illustrative visual of urban waterlogging during heavy northeast monsoon rain.',
    reportedRainfall: '215 mm in 24h at Nungambakkam (IMD, Nov 7, 2021); ~230 mm at DGP Office; ~210 mm at Ambattur',
    suggestedRainfallMm: 215.0,
    cause:
      'A low-pressure system and subsequent Bay of Bengal Depression (BOB 05) delivered sustained heavy northeast monsoon spells, rapidly filling Poondi, Puzhal, and Chembarambakkam reservoirs and saturating urban drains.',
    impactSummary:
      'Highest 24-hour November rainfall at Nungambakkam since 2015 caused severe street waterlogging, flooded subways, and prolonged disruption across low-lying pockets; GCC deployed high-capacity pumps and relief camps.',
    sourceLabel: 'The Hindu — Nov 2021 Rainfall Report',
    sourceUrl: 'https://www.thehindu.com/news/cities/chennai/',
    secondarySourceLabel: 'FloodList — Tamil Nadu Floods 2021',
    secondarySourceUrl: 'https://floodlist.com/',
  },
  {
    id: 'michaung-2023',
    name: '2023 Cyclone Michaung Flooding',
    location: 'Meenambakkam, Perungudi, Avadi & Adyar Corridor',
    dateLabel: 'December 3–5, 2023',
    category: 'Major Event',
    lat: 12.9876,
    lon: 80.1755,
    image: '/images/case-river-basin.jpg',
    imageCaption: 'Illustrative aerial visual of swollen coastal river channels and storm clouds.',
    reportedRainfall: 'IMD: ~280 mm Avadi, 230–250 mm Meenambakkam, 184 mm Nungambakkam; GCC panel logged 639.0 mm at Meenambakkam 6A Gate (Dec 4)',
    suggestedRainfallMm: 250.0,
    cause:
      'Severe Cyclonic Storm Michaung tracked parallel to the coast with outer rain bands stalling over Chennai, Tiruvallur, Kancheepuram, and Chengalpattu alongside gale winds up to 88 km/h at Meenambakkam.',
    impactSummary:
      'Runway waterlogging suspended flight operations at Chennai International Airport on Dec 4, suburban rail corridors flooded, proactive power cuts affected inundated wards, and boats were used for evacuations.',
    sourceLabel: 'IMD Cyclone Michaung Bulletin',
    sourceUrl: 'https://mausam.imd.gov.in/',
    secondarySourceLabel: 'The New Indian Express / GCC Reports',
    secondarySourceUrl: 'https://www.newindianexpress.com/cities/chennai',
  },
  {
    id: 'velachery',
    name: 'Historical Waterlogging in Velachery',
    location: 'Velachery & Pallikaranai Marsh Edge (Zone 13)',
    dateLabel: 'Recurring (e.g., 2015, 2021, 2023 Monsoons)',
    category: 'Neighborhood Hotspot',
    lat: 12.9815,
    lon: 80.2180,
    image: '/images/case-river-basin.jpg',
    imageCaption: 'Illustrative visual of urban development bordering coastal marshland basins.',
    reportedRainfall: 'Recurring stagnation documented during >65–200+ mm/24h NE monsoon events (no single station figure specific to all streets)',
    suggestedRainfallMm: 120.0,
    cause:
      'Situated beside the Pallikaranai Marshland, rapid urban expansion reduced natural wetland retention and fragmented drainage channels, leaving low-lying residential layouts unable to drain runoff quickly.',
    impactSummary:
      'Repeated basement/ground-floor waterlogging around Vijayanagar and West Velachery. Note: our current ML prototype under-scores Velachery (Low, 0.424) because DEM elevation and marsh/drainage layers are unavailable.',
    sourceLabel: 'OpenCity — Chennai Flooding Data',
    sourceUrl: 'https://data.opencity.in/dataset/chennai-flooding-data',
    secondarySourceLabel: 'The India Forum — Urban Flooding Analysis',
    secondarySourceUrl: 'https://www.theindiaforum.in/',
  },
  {
    id: 'tambaram',
    name: 'Historical Flooding in Tambaram',
    location: 'Tambaram, Mudichur & Southern Suburbs (Adyar Sub-Basin)',
    dateLabel: 'Recurring (Extreme Peak: Dec 1, 2015)',
    category: 'Neighborhood Hotspot',
    lat: 12.9249,
    lon: 80.1000,
    image: '/images/case-monsoon-street.jpg',
    imageCaption: 'Illustrative visual of suburban monsoon road inundation.',
    reportedRainfall: '494.2 mm in 24h on Dec 1, 2015 (SRG/IMD gauge at Tambaram)',
    suggestedRainfallMm: 150.0,
    cause:
      'Dense interconnected lakes and overflow channels in the Adyar sub-basin were narrowed or blocked by rapid suburban growth outside core GCC limits, causing lake spillover into residential layouts.',
    impactSummary:
      'Heavy monsoon spells repeatedly inundate Tambaram, Mudichur, and Varadharajapuram. In our API, Tambaram sits >5 km from 2005 surveyed Chennai depth points, so the response flags a data-quality note explicitly.',
    sourceLabel: 'OpenCity / SRG Historical Rain Records',
    sourceUrl: 'https://data.opencity.in/dataset/chennai-flooding-data',
  },
  {
    id: 'ambattur',
    name: 'Historical Flooding in Ambattur',
    location: 'Ambattur (Zone 7, Kosasthalaiyar / Cooum Basins)',
    dateLabel: 'Recurring (e.g., 2015, Nov 2021, Nov–Dec 2023)',
    category: 'Neighborhood Hotspot',
    lat: 13.1143,
    lon: 80.1548,
    image: '/images/case-monsoon-street.jpg',
    imageCaption: 'Illustrative visual of industrial and residential road waterlogging.',
    reportedRainfall: '~210 mm in Nov 2021 (The Hindu); 370.2 mm logged in GCC panel on Nov 10, 2023 (sensor peak — verify with IMD)',
    suggestedRainfallMm: 110.0,
    cause:
      'Rapid industrial and residential sprawl near Ambattur and Korattur lakes disrupted feeder canals and micro-topography, compounded by silted stormwater drains and incomplete outfall links.',
    impactSummary:
      'Knee- to waist-deep stagnation has affected low-lying layouts and industrial main roads during intense northeast monsoon spells.',
    sourceLabel: 'Greater Chennai Corporation (GCC)',
    sourceUrl: 'https://chennaicorporation.gov.in/',
    secondarySourceLabel: 'Citizen Matters Chennai',
    secondarySourceUrl: 'https://chennai.citizenmatters.in/',
  },
  {
    id: 'saidapet',
    name: 'Historical Flooding in Saidapet',
    location: 'Saidapet — Adyar River Floodplain (Zone 10 / 13)',
    dateLabel: 'Recurring (Severe: 2005, 2015, 2023)',
    category: 'Neighborhood Hotspot',
    lat: 13.0213,
    lon: 80.2231,
    image: '/images/hero-chennai-flood.jpg',
    imageCaption: 'Illustrative visual of dense urban neighborhoods adjacent to swollen floodplains.',
    reportedRainfall: 'Driven by both local heavy rain and upstream Chembarambakkam/Adyar catchment inflow (2005 IRS max depth: 7.0 units)',
    suggestedRainfallMm: 75.0,
    cause:
      'Situated directly along the Adyar River banks, where narrowed floodplain channels restrict carrying capacity during concurrent heavy local rain and high upstream reservoir discharge.',
    impactSummary:
      'Recorded the highest single flood depth (7.0 units) in the uploaded 2005 IRS hotspot dataset and suffered major inundation again in 2015.',
    sourceLabel: 'NIDM / OpenCity Historical Hotspot Data',
    sourceUrl: 'https://data.opencity.in/dataset/chennai-flooding-data',
  },
];
