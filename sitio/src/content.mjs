// Contenido de TrochaHN en inglés (principal) y español. Se edita aquí; `node build.mjs` genera el HTML.
// Regla: nada de cifras, instituciones ni resultados inventados. Lo que no existe se rotula «no existe todavía».
// Cifras de la hoja: salen de la app corriendo sobre los datos abiertos de Lepaterique (412 tramos, 178.4 km, 0 inspeccionados).

export const SITE = {
  url: 'https://trochahn.com',
  email: 'contact@trochahn.com',
  name: 'TrochaHN'
};

const en = {
  lang: 'en', locale: 'en_US', path: '/', altPath: '/es/', altLang: 'es', altLabel: 'Español', altName: 'Español',
  meta: {
    title: 'TrochaHN — Evidence for the rural roads of Honduras',
    description: 'Open prototype to rank which unpaved rural roads in Honduras to fix first, segment by segment, with field evidence, open data and visible sources.',
    ogTitle: 'TrochaHN — A road decides who gets cut off. We help communities prove it.',
    ogDescription: 'An open GIS prototype for the unpaved rural roads of Honduras: who depends on each segment, what state it is in and where the next lempira does the most good. Tested on open data from Lepaterique.',
    ogImageAlt: 'TrochaHN logo: a green map pin whose stem is a dirt road, on a sand background'
  },
  ui: { skip: 'Skip to content', menu: 'Menu', mainNav: 'Main', theme: 'Switch light / dark theme', home: 'TrochaHN home', open: 'Open the full-size screen' },
  nav: [
    { id: 'origin', label: 'Why' }, { id: 'fit', label: 'Where it fits' }, { id: 'product', label: 'The product' },
    { id: 'roadmap', label: 'Roadmap' }, { id: 'support', label: 'Support' }, { id: 'faq', label: 'Questions' }
  ],
  fit: {
    title: 'Where it fits.',
    thesis: 'Paved roads already have open tools. The dirt and gravel roads that rural Honduras depends on do not.',
    paras: [
      'Pavimentados, the computer-vision tool of the Inter-American Development Bank, detects pavement damage and road signs from video. It is built for asphalt.',
      'Most of the rural network that connects producers, schools and health centres in Honduras is earth or gravel. That is where TrochaHN works: it reads the state of each 500-metre segment, adds who depends on it, and ranks where to act first.',
      'TrochaHN does not compete with Pavimentados. It aims to cover the part of the network that Pavimentados was not built for, using the Honduran Road Manual and the regional maintenance references as its frame.'
    ],
    boxTitle: 'Who covers what',
    rows: [['Paved roads', 'Pavimentados (IDB)'], ['Earth and gravel roads', 'TrochaHN (prototype)']],
    source: 'Pavimentados description: IDB Code tool index',
    sourceUrl: 'https://code.iadb.org/en/tools/pavimentados'
  },
  cta: 'Contact',
  sheet: {
    title: 'Topographic sheet of Lepaterique, Honduras, 10 by 10 kilometres',
    desc: 'Contour lines every 20 metres from the Copernicus elevation model, streams, the unpaved tracks of the trial network divided into segments (500 metres in this trial), and in red the study road P-006.'
  },
  hero: {
    plateTitle: 'Sheet 1 · Lepaterique, Honduras',
    h1: 'A road decides who gets cut off. We help communities prove it.',
    lead: 'TrochaHN is an open GIS prototype for the unpaved rural roads of Honduras. It splits each road into segments, shows who depends on them and helps a municipality decide where the next lempira does the most good. Every number shows its source.',
    primary: 'Support the project', secondary: 'What exists and what does not',
    factsTitle: 'The trial in numbers',
    facts: [
      ['Network in the trial', '412 segments · 178 km'],
      ['Segments inspected in the field', '0 · fieldwork in preparation'],
      ['Parameters verified by a person', '0'],
      ['Trained vision models', '0']
    ],
    legendTitle: 'Legend',
    legend: [
      ['road focus', 'Study road P-006 (LEP-031, 7 km)'],
      ['road', 'Unpaved track in the trial network'],
      ['tick', 'End of a segment (500 m in the trial)'],
      ['water', 'Stream'],
      ['contour', 'Contour every 20 m, heavier every 100 m']
    ],
    caption: 'A 10 × 10 km window of the open-data trial. None of these segments has been inspected yet, so none is coloured by condition.',
    figLabel: 'Fig. 1',
    sources: 'Relief: Copernicus DEM GLO-30. Roads and streams: © OpenStreetMap contributors (ODbL). Places: GeoNames (CC BY 4.0).'
  },
  origin: {
    "title": "Why this exists.",
    "thesis": "Vulnerability is not only what a community lacks. It is also what it cannot prove.",
    "paras": [
      "In rural Honduras, whether a family can sell what it grows, reach a clinic or send a child to school often depends on a track that is only passable when it is dry. When the rains come, that road decides who is cut off.",
      "The people who depend on it rarely have the means to show, in terms an institution accepts, how exposed they are. And whoever has to choose which road to fix works with little money, scattered information and almost never an inspection record. Without evidence, it is hard to explain why this road and not that one.",
      "TrochaHN exists to change that. We want to help communities reach further (the markets, services and decisions that today sit behind a bad road) and to put in their hands, and in those of their municipalities, tools to analyse the factors that make a place vulnerable (access, population, services, climate, terrain, the state of the road), so that vulnerability is shown with evidence instead of argued from memory.",
      "The focus is the productive zones of Honduras, where a road is also a livelihood. The intention is to open the code and the method so that any municipality can inspect, challenge and reuse them."
    ],
    "boxTitle": "Factors on one map",
    "factors": [
      [
        "Roads and terrain",
        "built",
        "On the map"
      ],
      [
        "Communities and population",
        "built",
        "On the map"
      ],
      [
        "Schools",
        "built",
        "On the map"
      ],
      [
        "Climate (Open-Meteo)",
        "partial",
        "Partly"
      ],
      [
        "Health centres",
        "notbuilt",
        "No data"
      ],
      [
        "Productive zones",
        "notbuilt",
        "No data"
      ],
      [
        "Hazards",
        "notbuilt",
        "No data"
      ],
      [
        "Municipal vulnerability indicators",
        "notbuilt",
        "No data"
      ]
    ],
    "boxNote": "Open data for one municipality. Nothing has been validated with communities, and no household data is used.",
    "close": "So that the next decision about a road can rest on evidence."
  },
  support: {
    "title": "What we need, and how to help.",
    "lead": "Three things stand between the prototype and real evidence. Recommendations and in-kind support are welcome.",
    "needs": [
      [
        "Computer equipment",
        "A machine able to process terrain and imagery and to train and re-train the road-condition model. Today there is no trained model, and processing images and video takes computing power."
      ],
      [
        "Field trips",
        "Travel to walk and drive the roads, recording GPS video and photos. This is the evidence the project lacks today: no segment has been inspected yet."
      ],
      [
        "Image processing",
        "Turning field video into georeferenced, labelled frames, with a person marking each damage, so the open model can learn from real Honduran roads."
      ]
    ],
    "recoTitle": "Recommendations",
    "reco": "They are just as welcome: a road or a community worth studying, a method to review, a dataset we should use, someone who should see this. Challenge our assumptions; the more critical, the better.",
    "button": "Offer support or a recommendation",
    "subject": "TrochaHN: support or recommendation",
    "note": "TrochaHN is not yet a registered organisation and has no payment page. Write to us and we will agree a transparent way to proceed."
  },
  diff: {
    title: 'What sets it apart.',
    lead: 'Four commitments. The technique alone is not the point; the combination is. Each one shows where it stands today.',
    todayLabel: 'Today',
    items: [
      { status: 'partial', label: 'Partly', title: 'An open model, trained in the open', text: 'A road-condition detector from the YOLO family, trained step by step on photos and video of unpaved Honduran roads, labelled with the app’s own assisted-inspection tool. The aim is that the code, the method and the model can be inspected, retrained on a municipality’s own roads and challenged by anyone.', today: 'The training pipeline and the damage classes exist. There are no labelled photos and no trained model yet, and the model licence is not decided.' },
      { status: 'partial', label: 'Partly', title: 'Detection is where it starts, not where it ends', text: 'A box drawn on a photo does not tell a municipality what to do. Each reading is written onto the road segment, which already knows who depends on it, what it connects to and what weather it faces. The output is a reasoned order of work, not a list of potholes.', today: 'The segment record and the ranking exist on open data. The link from a vision model to the segment is not built.' },
      { status: 'built', label: 'Built', title: 'A real place, a source, and the gaps in view', text: 'Nothing is projected without a place, an inspection and evidence behind it. Every value carries its source, and what is unknown is shown as unknown instead of being filled in. A tool that says “I don’t know” is one a municipality can defend.', today: 'Enforced in the app now: segments without inspection are not ranked and read “no inspection”.' },
      { status: 'intent', label: 'Intention', title: 'Made for unpaved roads and small municipalities', text: 'Designed for the track that is passable only in the dry season, to run on a municipality’s own computer with no per-image fee, and to keep real data with whoever collects it: only aggregates by community or municipality are ever shared.', today: 'A design goal. It has not been tested on a municipality’s own equipment.' }
    ],
    close: 'None of these ideas is new on its own. What we are building is the combination, in the open and with its status in plain view.'
  },
  aims: {
    title: 'What we want to build, and where each part stands.',
    lead: '“Built” means it exists as working, tested code on open data. It does not mean validated.',
    head: ['Aim', 'Today'],
    items: [
      { status: 'built', label: 'Built', title: 'One map, every layer', text: 'Road network, terrain, climate, services and communities on the same segment, from open data for one municipality.' },
      { status: 'partial', label: 'Partly', title: 'Evidence of vulnerability in productive zones', text: 'The factors that make a place vulnerable (access to services, population, climate, terrain, road condition) on one map, so a community can show it with evidence. Productive-zone data and the municipal vulnerability indicators are still missing, and the app says so.' },
      { status: 'partial', label: 'Partly', title: 'Condition from evidence', text: 'Video logging, georeferenced frames and assisted inspection (a person marks each damage) exist. There is no field footage yet and no trained model.' },
      { status: 'built', label: 'Built', title: 'A transparent ranking', text: 'Multi-criteria priority with visible weights. Every weight is an assumption, and the app refuses to rank a segment nobody has inspected.' },
      { status: 'notbuilt', label: 'Not built', title: '“What if?” scenarios', text: 'How long a treatment would last and how much rain it would resist, on a real place. It needs field evidence first. No evidence, no projection.' },
      { status: 'notbuilt', label: 'Not started', title: 'Measure again and calibrate', text: 'Re-inspections to check each reading and calibrate the model, road by road.' },
      { status: 'intent', label: 'Intention', title: 'Open for municipalities', text: 'Code and methodology released as open source. Code under Apache 2.0, documentation under CC BY 4.0. Real data stays with whoever collects it.' }
    ]
  },
  product: {
    title: 'The product, as it runs today.',
    lead: 'Screens from the working app on the Lepaterique trial. Open data only; not a validated case.',
    details: [
      { id: 'map', letter: 'A', title: 'Map', alt: 'Screen of the TrochaHN app: a map of the Lepaterique road network with communities, schools and streams, and a panel of territory layers.', text: 'Every segment coloured by priority, condition, climate risk or environmental level, with communities, schools and streams as optional layers. A layer without data says so.' },
      { id: 'condition', letter: 'C', title: 'Condition', alt: 'Screen of the TrochaHN app: the Lepaterique road network coloured by condition. Every segment is grey, under the legend entry “Not inspected”.', text: 'The same network recoloured by condition. Every segment is grey, “Not inspected”, because none has been inspected in the field yet. The app shows the gap instead of inventing a reading. This is where the result of an assisted inspection will appear.' },
      { id: 'sections', letter: 'E', title: 'Typical sections', alt: 'Screen of the TrochaHN app: cross-section of segment LEP-031-04000 drawn over the terrain of the elevation model, with the cut in brown, the fill in purple and tabs to compare typical sections.', text: 'The cross-section of a segment drawn over real terrain from the elevation model (31 m pixel): cut, fill and gravel for each typical section of the Road Manual. Slopes and ditch dimensions are assumptions, and the screen says so. Terrain exists for 59 of the 412 segments; the rest cannot be drawn.' },
      { id: 'priority', letter: 'B', title: 'Priority', alt: 'Screen of the TrochaHN app: priority ranking with a budget slider and criteria weights, and a notice that 412 segments have no inspection.', text: 'A budget slider and visible weights re-rank the network. With no inspections loaded the app says there is nothing to rank yet and lists the 412 segments still unseen, instead of inventing an order.' },
      { id: 'zone', letter: 'D', title: 'Zone', alt: 'Screen of the TrochaHN app: zone view showing communities with and without access to services within a stated threshold.', text: 'Which communities reach schools, clinics and markets within a stated threshold, measured along the road network. The thresholds are assumptions, and the screen says so.' }
    ],
    clip: { letter: 'F', title: 'In use', alt: 'Short screen recording of the app: the map is recoloured by priority, condition, climate risk and environmental level, then zoomed in and out. The condition view is grey everywhere.', text: 'Recolouring the network by priority, condition, climate risk and environmental level, then zooming in. In the condition view every segment is grey because none has been inspected. No audio, no personal data.' },
    note: 'Captured from the app running locally. Map data © OpenStreetMap contributors.'
  },
  how: {
    title: 'From a walk along the road to a defensible decision.',
    lead: 'Everything hangs on the segment: a short stretch of road with its own ID (500 m in the trial). Each module writes its indicators onto the segment, and the ranking combines them. The stations below are four steps along that road.',
    steps: [
      { station: '0+000', title: 'Walk the road', text: 'A field visit with GPS video and photos records what the road really looks like.' },
      { station: '0+500', title: 'Read the road', text: 'The road is cut into segments. A person marks the damage frame by frame and the system turns it into a condition reading. Assisted inspection, no black box.' },
      { station: '1+000', title: 'Weigh the need', text: 'Condition is combined with who the road serves (schools, clinics, markets, producers) and with climate and environmental exposure.' },
      { station: '1+500', title: 'Test the options', tag: 'Not built', text: 'Compare treatments and seasons before spending, then re-measure to see what happened.' }
    ]
  },
  notes: {
    title: 'General notes.',
    lead: 'What anyone should know before trusting a screen on this page.',
    items: [
      'The sheet and the screens use open data for one municipality: OpenStreetMap, GeoNames, Giga, WorldPop, Open-Meteo, Copernicus DEM and the national administrative boundaries. It is a trial, not a validated case.',
      'Nothing has been inspected in the field. The app shows “no inspection” and refuses to invent a condition, a treatment or a cost for those segments.',
      'Every cost, weight, threshold and cycle is a declared assumption with its source. None has been verified by a responsible person yet.',
      'Every value the system shows says where it comes from. When it has no source, it says “no source”.',
      'The scenario engine does not exist. The computer-vision pipeline exists, but no model has been trained: there are no labelled photos yet.',
      'It is decision support. It does not replace the judgment or responsibility of the engineer or the competent authority, and its environmental screening and road classification are not legal procedures.',
      'We work with aggregates by community or municipality, never with household or personal data. Faces and licence plates will be blurred before any media is shared.',
      'The intention is to release code and methodology as open source for municipalities. Code is licensed under Apache 2.0 and documentation under CC BY 4.0. Third-party data keeps its own licence.'
    ]
  },
  roadmap: {
    title: 'Revisions: where we started, where we are, what comes next.',
    lead: 'Open items are marked in red.',
    asOf: 'Status as of',
    head: ['Rev.', 'Stage', 'Status'],
    status: { done: 'Done', progress: 'Running', next: 'Next', planned: 'Planned' },
    items: [
      { status: 'done', title: 'The idea and the method', text: 'One shared picture for rural-road decisions: data model, modules and method defined.' },
      { status: 'done', title: 'Working prototype', text: 'Road network split into segments (500 m in the trial), condition index, treatment rules, costs, multi-criteria priority and service coverage, covered by automated tests.' },
      { status: 'progress', title: 'Open-data trial', text: 'The platform running on one real municipality with open data: network, population, climate, terrain. A trial, not a validated case.' },
      { status: 'next', title: 'Field evidence', text: 'Field visits with GPS video and photos, and assisted inspection to record the real condition of each segment.' },
      { status: 'planned', title: 'Terrain, climate and costs with sources', text: 'Real elevation and rainfall, and costs and rules backed by cited sources, replacing declared assumptions one by one.' },
      { status: 'planned', title: 'First closed case and re-inspection', text: 'A complete case from field to decision, then a second inspection to check how well the first reading held up.' },
      { status: 'planned', title: 'Scenario engine', text: 'Ask “what if?” on a real road: how long a treatment lasts, how much rain it withstands, summer versus rainy season, always with a range. Does not exist yet.' },
      { status: 'planned', title: 'Assisted computer vision', text: 'A model that suggests damage on video frames while a person confirms every mark. No model has been trained yet.' },
      { status: 'planned', title: 'Open release for municipalities', text: 'Code and methodology opened up with a licence, privacy safeguards and a short guide for municipalities.' }
    ]
  },
  connect: {
    title: 'Write to us.',
    text: 'We are looking for people who live with rural roads every day. Review the method, share what you know from the field, help us choose a pilot road.',
    button: SITE.email,
    who: [
      { title: 'Municipalities', text: 'Tell us which decisions you struggle to document.' },
      { title: 'Engineers and researchers', text: 'Challenge our assumptions. The more critical, the better.' },
      { title: 'Partners and funders', text: 'Help us take the prototype to real roads, responsibly.' }
    ]
  },
  faq: {
    title: 'Questions',
    items: [
      { q: 'What is TrochaHN?', a: 'TrochaHN is a GIS platform in development for managing unpaved rural roads in Honduras. It splits the network into segments, reads their condition from field evidence, combines it with social, productive and climate criteria, and helps decide where investment does the most good. The name comes from “trocha”, a rural track or trail.' },
      { q: 'Why does TrochaHN exist?', a: 'It starts from the vulnerability of rural communities in Honduras, whose access to markets, services and decisions often depends on a road that is passable only in the dry season. We want to help them reach further, and to give them and their municipalities tools to analyse the factors behind that vulnerability and show it with evidence, beginning with productive zones. Today it is a prototype on open data for one municipality, and nothing has been validated with communities.' },
      { q: 'Is the data on this site real?', a: 'The sheet and the app screens use real open data for one municipality, Lepaterique. It is a trial, not a validated case: nothing has been inspected in the field yet. We never publish household or personal data.' },
      { q: 'Does it replace an engineer or a technical study?', a: 'No. It is a decision-support tool. It does not replace the judgment or the responsibility of the engineer or the competent authority, and its environmental screening and road classification are not legal procedures.' },
      { q: 'Is it open source and free?', a: 'The intention is to release the code and the methodology as open source for municipalities. Code is licensed under Apache 2.0 and documentation under CC BY 4.0. Third-party data keeps its own licence, and real data belongs to whoever collects it.' },
      { q: 'When will scenarios be available?', a: 'The scenario engine does not exist yet. It depends on real field evidence, and we will not call its results predictions until they have been calibrated with re-inspections.' },
      { q: 'How is TrochaHN different from Pavimentados?', a: 'Pavimentados, from the Inter-American Development Bank, detects damage on paved roads from video. TrochaHN is aimed at earth and gravel roads, which most of the rural network in Honduras is made of, and goes past detection: each reading lands on a 500-metre segment together with who depends on it and what weather it faces, and the result is a ranked list of where to act first. We have not benchmarked the two and we do not claim to be better.' },
      { q: 'Where is it being tested?', a: 'In Lepaterique, Francisco Morazán, on open data: 412 segments and 178 km of unpaved roads. No segment has been inspected in the field yet; the field survey is being prepared.' },
      { q: 'How can I help or donate?', a: 'Recommendations, reviews of the method and in-kind support are welcome now: computer equipment, help with field trips and image processing. TrochaHN is not yet a registered organisation and has no payment page, so write to '+SITE.email+' and we will agree a transparent way to proceed.' },
      { q: 'Who is behind it?', a: 'For now, one person: a Honduran civil engineer with experience in GIS, projects and rural roads. TrochaHN is not yet a registered organisation. To review the method or collaborate, write to ' + SITE.email + '.' }
    ]
  },
  footer: {
    sheet: 'Sheet', edition: 'Edition', sources: 'Data credits', contact: 'Contact', site: 'This site', rights: 'All rights reserved.',
    credits: [['Relief', 'Copernicus DEM GLO-30', 'https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM'], ['Roads and streams', '© OpenStreetMap contributors · ODbL', 'https://www.openstreetmap.org/copyright'], ['Places', 'GeoNames · CC BY 4.0', 'https://www.geonames.org/']],
    about: 'A GIS platform in development to decide where to invest in unpaved rural roads in Honduras.',
    disclaimer: 'TrochaHN is a decision-support tool under development. Its environmental screening and road classification are not legal procedures or legal categorizations. Results depend on assumptions that have not been validated and must be reviewed by the responsible engineer before any decision.',
    logoNote: 'Logo pending.'
  }
};

const es = {
  lang: 'es', locale: 'es_HN', path: '/es/', altPath: '/', altLang: 'en', altLabel: 'English', altName: 'English',
  meta: {
    title: 'TrochaHN — Evidencia para los caminos rurales de Honduras',
    description: 'Prototipo abierto para decidir qué caminos rurales no pavimentados de Honduras atender primero, tramo por tramo, con evidencia de campo y fuentes visibles.',
    ogTitle: 'TrochaHN — Un camino decide quién queda aislado. Ayudamos a demostrarlo.',
    ogDescription: 'Prototipo SIG abierto para los caminos rurales no pavimentados de Honduras: quién depende de cada tramo, en qué estado está y dónde rinde más el próximo lempira. Probado con datos abiertos de Lepaterique.',
    ogImageAlt: 'Logo de TrochaHN: un pin de mapa verde cuyo tronco es un camino de tierra, sobre fondo arena'
  },
  ui: { skip: 'Saltar al contenido', menu: 'Menú', mainNav: 'Principal', theme: 'Cambiar tema claro / oscuro', home: 'Inicio de TrochaHN', open: 'Abrir la pantalla en tamaño completo' },
  nav: [
    { id: 'origin', label: 'Por qué' }, { id: 'fit', label: 'Dónde encaja' }, { id: 'product', label: 'El producto' },
    { id: 'roadmap', label: 'Ruta' }, { id: 'support', label: 'Apoyo' }, { id: 'faq', label: 'Preguntas' }
  ],
  fit: {
    title: 'Dónde encaja.',
    thesis: 'Los caminos pavimentados ya tienen herramientas abiertas. Los de tierra y grava, de los que depende la Honduras rural, todavía no.',
    paras: [
      'Pavimentados, la herramienta de visión por computador del Banco Interamericano de Desarrollo, detecta daños en el pavimento y señales viales a partir de video. Está hecha para el asfalto.',
      'La mayor parte de la red rural que conecta a productores, escuelas y centros de salud en Honduras es de tierra o grava. Ahí trabaja TrochaHN: lee el estado de cada tramo de 500 metros, le suma quién depende de él y ordena dónde actuar primero.',
      'TrochaHN no compite con Pavimentados. Busca cubrir la parte de la red para la que Pavimentados no fue hecha, con el Manual de Carreteras de Honduras y las referencias regionales de mantenimiento como marco.'
    ],
    boxTitle: 'Quién cubre qué',
    rows: [['Caminos pavimentados', 'Pavimentados (BID)'], ['Caminos de tierra y grava', 'TrochaHN (prototipo)']],
    source: 'Descripción de Pavimentados: índice de herramientas Code del BID',
    sourceUrl: 'https://code.iadb.org/en/tools/pavimentados'
  },
  cta: 'Contacto',
  sheet: {
    title: 'Hoja topográfica de Lepaterique, Honduras, de 10 por 10 kilómetros',
    desc: 'Curvas de nivel cada 20 metros del modelo de elevación Copernicus, quebradas, los caminos no pavimentados de la red de prueba divididos en tramos (de 500 metros en esta prueba) y, en rojo, el camino de estudio P-006.'
  },
  hero: {
    plateTitle: 'Hoja 1 · Lepaterique, Honduras',
    h1: 'Un camino decide quién queda aislado. Ayudamos a demostrarlo.',
    lead: 'TrochaHN es un prototipo SIG abierto para los caminos rurales no pavimentados de Honduras. Divide cada camino en tramos, muestra quién depende de ellos y ayuda a la municipalidad a decidir dónde rinde más el próximo lempira. Cada cifra muestra su fuente.',
    primary: 'Apoyar el proyecto', secondary: 'Qué existe y qué no',
    factsTitle: 'La prueba en cifras',
    facts: [
      ['Red de la prueba', '412 tramos · 178 km'],
      ['Tramos inspeccionados en campo', '0 · campo en preparación'],
      ['Parámetros verificados por una persona', '0'],
      ['Modelos de visión entrenados', '0']
    ],
    legendTitle: 'Leyenda',
    legend: [
      ['road focus', 'Camino de estudio P-006 (LEP-031, 7 km)'],
      ['road', 'Camino no pavimentado de la red de prueba'],
      ['tick', 'Fin de un tramo (500 m en la prueba)'],
      ['water', 'Quebrada o río'],
      ['contour', 'Curva de nivel cada 20 m, más gruesa cada 100 m']
    ],
    caption: 'Ventana de 10 × 10 km de la prueba con datos abiertos. Ninguno de estos tramos ha sido inspeccionado, por eso ninguno se colorea por condición.',
    figLabel: 'Fig. 1',
    sources: 'Relieve: Copernicus DEM GLO-30. Caminos y quebradas: © colaboradores de OpenStreetMap (ODbL). Lugares: GeoNames (CC BY 4.0).'
  },
  origin: {
    "title": "Por qué existe.",
    "thesis": "La vulnerabilidad no es solo lo que le falta a una comunidad. Es también lo que no puede demostrar.",
    "paras": [
      "En la Honduras rural, que una familia pueda vender lo que cultiva, llegar a un centro de salud o mandar a un niño a la escuela depende muchas veces de una trocha que solo se puede usar cuando está seco. Cuando llegan las lluvias, ese camino decide quién queda aislado.",
      "Quienes dependen de él rara vez tienen cómo demostrar, en los términos que una institución acepta, qué tan expuestos están. Y quien debe escoger cuál camino arreglar trabaja con poco dinero, información dispersa y casi nunca un registro de inspección. Sin evidencia cuesta explicar por qué este camino y no aquel.",
      "TrochaHN existe para cambiar eso. Queremos ayudar a las comunidades a tener más alcance (a los mercados, los servicios y las decisiones que hoy quedan detrás de un mal camino) y poner en sus manos, y en las de sus municipalidades, herramientas para analizar los factores que vuelven vulnerable a un lugar (acceso, población, servicios, clima, terreno, estado del camino), de modo que la vulnerabilidad se muestre con evidencia y no se discuta de memoria.",
      "El foco son las zonas productoras de Honduras, donde un camino también es un medio de vida. La intención es abrir el código y el método para que cualquier municipalidad pueda revisarlos, cuestionarlos y reutilizarlos."
    ],
    "boxTitle": "Factores en un solo mapa",
    "factors": [
      [
        "Caminos y terreno",
        "built",
        "En el mapa"
      ],
      [
        "Comunidades y población",
        "built",
        "En el mapa"
      ],
      [
        "Escuelas",
        "built",
        "En el mapa"
      ],
      [
        "Clima (Open-Meteo)",
        "partial",
        "Parcial"
      ],
      [
        "Centros de salud",
        "notbuilt",
        "Sin datos"
      ],
      [
        "Zonas productivas",
        "notbuilt",
        "Sin datos"
      ],
      [
        "Amenazas",
        "notbuilt",
        "Sin datos"
      ],
      [
        "Indicadores municipales de vulnerabilidad",
        "notbuilt",
        "Sin datos"
      ]
    ],
    "boxNote": "Datos abiertos de un municipio. Nada se ha validado con comunidades y no se usan datos de hogares.",
    "close": "Para que la próxima decisión sobre un camino pueda apoyarse en evidencia."
  },
  support: {
    "title": "Qué necesitamos y cómo ayudar.",
    "lead": "Tres cosas separan al prototipo de la evidencia real. Son bienvenidas las recomendaciones y el apoyo en especie.",
    "needs": [
      [
        "Equipo de cómputo",
        "Una máquina capaz de procesar terreno e imágenes y de entrenar y reentrenar el modelo de condición del camino. Hoy no hay modelo entrenado, y procesar imágenes y video exige capacidad de cómputo."
      ],
      [
        "Recorridos de campo",
        "Viajes para recorrer los caminos y registrar video con GPS y fotos. Es la evidencia que hoy falta: ningún tramo se ha inspeccionado todavía."
      ],
      [
        "Procesamiento de imágenes",
        "Convertir el video de campo en fotogramas georreferenciados y etiquetados, con una persona marcando cada daño, para que el modelo abierto aprenda de caminos reales de Honduras."
      ]
    ],
    "recoTitle": "Recomendaciones",
    "reco": "También son bienvenidas: un camino o una comunidad que valga la pena estudiar, un método que revisar, un conjunto de datos que deberíamos usar, alguien que deba conocer esto. Cuestionen nuestros supuestos; cuanto más críticos, mejor.",
    "button": "Ofrecer apoyo o una recomendación",
    "subject": "TrochaHN: apoyo o recomendación",
    "note": "TrochaHN todavía no está constituido y no tiene página de pago. Escríbenos y acordamos una forma transparente de hacerlo."
  },
  diff: {
    title: 'Qué lo distingue.',
    lead: 'Cuatro compromisos. La técnica sola no es el punto; lo es la combinación. Cada uno muestra en qué punto está hoy.',
    todayLabel: 'Hoy',
    items: [
      { status: 'partial', label: 'Parcial', title: 'Un modelo abierto, entrenado a la vista', text: 'Un detector de condición de caminos de la familia YOLO, entrenado paso a paso con fotos y video de caminos no pavimentados de Honduras, etiquetados con la propia herramienta de inspección asistida de la app. La meta es que el código, el método y el modelo puedan ser revisados, reentrenados con los caminos de cada municipalidad y cuestionados por cualquiera.', today: 'Existen el pipeline de entrenamiento y las clases de daño. Todavía no hay fotos etiquetadas ni modelo entrenado, y la licencia del modelo no está decidida.' },
      { status: 'partial', label: 'Parcial', title: 'Detectar es el comienzo, no el final', text: 'Un recuadro dibujado sobre una foto no le dice a una municipalidad qué hacer. Cada lectura se escribe en el tramo del camino, que ya sabe quién depende de él, con qué se conecta y a qué clima se enfrenta. El resultado es un orden de trabajo razonado, no una lista de baches.', today: 'Existen el registro del tramo y la priorización con datos abiertos. El enlace entre un modelo de visión y el tramo no está construido.' },
      { status: 'built', label: 'Hecho', title: 'Un lugar real, una fuente y los vacíos a la vista', text: 'Nada se proyecta sin un lugar, una inspección y evidencia detrás. Cada valor lleva su fuente, y lo que no se sabe se muestra como desconocido en lugar de rellenarse. Una herramienta que dice «no lo sé» es una que una municipalidad puede defender.', today: 'Ya se cumple en la app: los tramos sin inspección no se priorizan y dicen «sin inspección».' },
      { status: 'intent', label: 'Intención', title: 'Hecho para caminos no pavimentados y municipios pequeños', text: 'Pensado para la trocha que solo se puede usar en verano, para correr en el propio computador de la municipalidad sin costo por imagen, y para que los datos reales queden con quien los recoge: solo se comparten agregados por comunidad o municipio.', today: 'Es una meta de diseño. No se ha probado en un equipo de una municipalidad.' }
    ],
    close: 'Ninguna de estas ideas es nueva por sí sola. Lo que construimos es la combinación, a la vista y con su estado a la luz.'
  },
  aims: {
    title: 'Qué queremos construir y en qué punto está cada parte.',
    lead: '«Hecho» significa que existe como código que funciona y tiene pruebas, con datos abiertos. No significa validado.',
    head: ['Objetivo', 'Hoy'],
    items: [
      { status: 'built', label: 'Hecho', title: 'Un mapa, todas las capas', text: 'Red vial, terreno, clima, servicios y comunidades sobre el mismo tramo, con datos abiertos de un municipio.' },
      { status: 'partial', label: 'En parte', title: 'Evidencia de vulnerabilidad en zonas productoras', text: 'Los factores que vuelven vulnerable a un lugar (acceso a servicios, población, clima, terreno, condición del camino) en un solo mapa, para que una comunidad pueda mostrarla con evidencia. Faltan los datos de zonas productivas y los indicadores municipales de vulnerabilidad, y la app lo dice.' },
      { status: 'partial', label: 'En parte', title: 'Condición a partir de evidencia', text: 'Existen el registro de videos, los fotogramas georreferenciados y la inspección asistida (una persona marca cada daño). Todavía no hay video de campo ni modelo entrenado.' },
      { status: 'built', label: 'Hecho', title: 'Una priorización transparente', text: 'Prioridad multicriterio con pesos visibles. Todos los pesos son supuestos, y la app se niega a ordenar un tramo que nadie ha inspeccionado.' },
      { status: 'notbuilt', label: 'No existe', title: 'Escenarios de «¿y si…?»', text: 'Cuánto duraría un tratamiento y cuánta lluvia resistiría, sobre un lugar real. Primero necesita evidencia de campo. Sin evidencia no hay proyección.' },
      { status: 'notbuilt', label: 'No iniciado', title: 'Volver a medir y calibrar', text: 'Reinspecciones para comprobar cada lectura y calibrar el modelo, camino por camino.' },
      { status: 'intent', label: 'Intención', title: 'Abierto para las municipalidades', text: 'Código y metodología como código abierto. Código bajo Apache 2.0 y documentación bajo CC BY 4.0. Los datos reales siguen siendo de quien los levanta.' }
    ]
  },
  product: {
    title: 'El producto, tal como funciona hoy.',
    lead: 'Pantallas de la app en funcionamiento sobre la prueba de Lepaterique. Solo datos abiertos; no es un caso validado.',
    details: [
      { id: 'map', letter: 'A', title: 'Mapa', alt: 'Pantalla de la app TrochaHN: mapa de la red vial de Lepaterique con comunidades, escuelas y ríos, y un panel de capas del territorio.', text: 'Cada tramo coloreado por prioridad, condición, riesgo climático o nivel ambiental, con comunidades, escuelas y ríos como capas opcionales. Una capa sin datos lo dice.' },
      { id: 'condition', letter: 'C', title: 'Condición', alt: 'Pantalla de la app TrochaHN: la red vial de Lepaterique coloreada por condición. Todos los tramos están en gris, bajo la entrada «No inspeccionado» de la leyenda.', text: 'La misma red recoloreada por condición. Todos los tramos están en gris, «No inspeccionado», porque ninguno se ha inspeccionado en campo todavía. La app muestra el vacío en lugar de inventar una lectura. Aquí aparecerá el resultado de una inspección asistida.' },
      { id: 'sections', letter: 'E', title: 'Secciones típicas', alt: 'Pantalla de la app TrochaHN: corte transversal del tramo LEP-031-04000 dibujado sobre el terreno del modelo de elevación, con el corte en café, el relleno en morado y pestañas para comparar secciones típicas.', text: 'El corte transversal de un tramo dibujado sobre el terreno real del modelo de elevación (píxel de 31 m): corte, relleno y balasto de cada sección típica del Manual de Carreteras. Los taludes y las medidas de la cuneta son supuestos, y la pantalla lo dice. Hay terreno para 59 de los 412 tramos; el resto no se puede dibujar.' },
      { id: 'priority', letter: 'B', title: 'Prioridad', alt: 'Pantalla de la app TrochaHN: priorización con un control de presupuesto y pesos de criterios, y un aviso de que 412 tramos no tienen inspección.', text: 'Un control de presupuesto y pesos visibles reordenan la red. Sin inspecciones cargadas, la app dice que todavía no hay nada que ordenar y lista los 412 tramos sin ver, en vez de inventar un orden.' },
      { id: 'zone', letter: 'D', title: 'Zona', alt: 'Pantalla de la app TrochaHN: vista de zona con comunidades con y sin acceso a servicios dentro de un umbral declarado.', text: 'Qué comunidades llegan a escuelas, centros de salud y mercados dentro de un umbral declarado, medido sobre la red vial. Los umbrales son supuestos y la pantalla lo dice.' }
    ],
    clip: { letter: 'F', title: 'En uso', alt: 'Grabación corta de la app: el mapa se recolorea por prioridad, condición, riesgo climático y nivel ambiental, y luego se acerca y se aleja. En la vista de condición todo está en gris.', text: 'Recolorear la red por prioridad, condición, riesgo climático y nivel ambiental, y acercar el mapa. En la vista de condición todos los tramos están en gris porque ninguno se ha inspeccionado. Sin audio ni datos personales.' },
    note: 'Capturas de la app corriendo en local. Datos del mapa © colaboradores de OpenStreetMap.'
  },
  how: {
    title: 'De caminar el camino a una decisión defendible.',
    lead: 'Todo gira alrededor del tramo: un trecho corto de camino con su propio ID (de 500 m en la prueba). Cada módulo escribe sus indicadores en el tramo y la priorización los combina. Las estaciones de abajo son cuatro pasos a lo largo de ese camino.',
    steps: [
      { station: '0+000', title: 'Caminar el camino', text: 'Una visita de campo con video y fotos con GPS registra cómo es de verdad el camino.' },
      { station: '0+500', title: 'Leer el camino', text: 'El camino se corta en tramos. Una persona marca el daño fotograma a fotograma y el sistema lo convierte en una lectura de condición. Inspección asistida, sin caja negra.' },
      { station: '1+000', title: 'Pesar la necesidad', text: 'La condición se combina con a quién sirve el camino (escuelas, centros de salud, mercados, productores) y con la exposición climática y ambiental.' },
      { station: '1+500', title: 'Probar las opciones', tag: 'No existe', text: 'Comparar tratamientos y épocas antes de gastar y volver a medir para ver qué pasó.' }
    ]
  },
  notes: {
    title: 'Notas generales.',
    lead: 'Lo que cualquiera debería saber antes de confiar en una pantalla de esta página.',
    items: [
      'La hoja y las pantallas usan datos abiertos de un municipio: OpenStreetMap, GeoNames, Giga, WorldPop, Open-Meteo, Copernicus DEM y los límites administrativos nacionales. Es una prueba, no un caso validado.',
      'Nada se ha inspeccionado en campo. La app muestra «sin inspección» y se niega a inventar una condición, un tratamiento o un costo para esos tramos.',
      'Todo costo, peso, umbral y ciclo es un supuesto declarado, con su fuente. Ninguno ha sido verificado todavía por una persona responsable.',
      'Todo valor que muestra el sistema dice de dónde sale. Cuando no tiene fuente, dice «sin fuente».',
      'El motor de escenarios no existe. El flujo de visión por computador existe, pero no se ha entrenado ningún modelo: todavía no hay fotos etiquetadas.',
      'Es una herramienta de apoyo a la decisión. No sustituye el criterio ni la responsabilidad del ingeniero ni de la autoridad competente, y su tamizaje ambiental y su clasificación vial no son trámites legales.',
      'Se trabaja con agregados por comunidad o municipio, nunca con datos de hogares ni de personas. Los rostros y las placas se difuminarán antes de compartir cualquier material.',
      'La intención es liberar código y metodología como código abierto para las municipalidades. El código se licencia bajo Apache 2.0 y la documentación bajo CC BY 4.0. Los datos de terceros conservan su propia licencia.'
    ]
  },
  roadmap: {
    title: 'Revisiones: de dónde partimos, dónde estamos y qué sigue.',
    lead: 'Lo que sigue abierto va marcado en rojo.',
    asOf: 'Estado a',
    head: ['Rev.', 'Etapa', 'Estado'],
    status: { done: 'Hecho', progress: 'En marcha', next: 'Sigue', planned: 'Planeado' },
    items: [
      { status: 'done', title: 'La idea y el método', text: 'Una imagen compartida para decidir sobre caminos rurales: modelo de datos, módulos y método definidos.' },
      { status: 'done', title: 'Prototipo funcional', text: 'Red vial dividida en tramos (de 500 m en la prueba), índice de condición, reglas de tratamiento, costos, priorización multicriterio y cobertura de servicios, con pruebas automáticas.' },
      { status: 'progress', title: 'Prueba con datos abiertos', text: 'La plataforma corriendo sobre un municipio real con datos abiertos: red, población, clima, terreno. Una prueba, no un caso validado.' },
      { status: 'next', title: 'Evidencia de campo', text: 'Visitas con video y fotos con GPS, e inspección asistida para registrar la condición real de cada tramo.' },
      { status: 'planned', title: 'Terreno, clima y costos con fuente', text: 'Elevación y lluvia reales, y costos y reglas respaldados por fuentes citadas, reemplazando supuestos declarados uno por uno.' },
      { status: 'planned', title: 'Primer caso cerrado y reinspección', text: 'Un caso completo del campo a la decisión y una segunda inspección para comprobar cuánto aguantó la primera lectura.' },
      { status: 'planned', title: 'Motor de escenarios', text: 'Preguntar «¿y si…?» sobre un camino real: cuánto dura un tratamiento, cuánta lluvia resiste, verano frente a invierno, siempre con un rango. Todavía no existe.' },
      { status: 'planned', title: 'Visión por computador asistida', text: 'Un modelo que sugiere daños en fotogramas de video mientras una persona confirma cada marca. Todavía no se ha entrenado ningún modelo.' },
      { status: 'planned', title: 'Liberación abierta para municipalidades', text: 'Código y metodología abiertos con licencia, protecciones de privacidad y una guía breve para municipalidades.' }
    ]
  },
  connect: {
    title: 'Escríbenos.',
    text: 'Buscamos a quienes conviven con los caminos rurales todos los días. Revisar el método, compartir lo que saben del campo, ayudarnos a escoger un camino piloto.',
    button: SITE.email,
    who: [
      { title: 'Municipalidades', text: 'Cuéntennos qué decisiones les cuesta documentar.' },
      { title: 'Ingenieros e investigadores', text: 'Cuestionen nuestros supuestos. Mientras más críticos, mejor.' },
      { title: 'Aliados y financiadores', text: 'Ayúdennos a llevar el prototipo a caminos reales, con responsabilidad.' }
    ]
  },
  faq: {
    title: 'Preguntas',
    items: [
      { q: '¿Qué es TrochaHN?', a: 'TrochaHN es una plataforma SIG en desarrollo para gestionar caminos rurales no pavimentados de Honduras. Divide la red en tramos, lee su condición a partir de evidencia de campo, la combina con criterios sociales, productivos y climáticos y ayuda a decidir dónde la inversión rinde más. El nombre viene de «trocha», un camino rural.' },
      { q: '¿Por qué existe TrochaHN?', a: 'Nace de la vulnerabilidad de las comunidades rurales de Honduras, cuyo acceso a mercados, servicios y decisiones depende muchas veces de un camino que solo se puede usar en verano. Queremos ayudarlas a tener más alcance y darles a ellas y a sus municipalidades herramientas para analizar los factores detrás de esa vulnerabilidad y mostrarla con evidencia, empezando por las zonas productoras. Hoy es un prototipo con datos abiertos de un municipio, y nada se ha validado con comunidades.' },
      { q: '¿Son reales los datos de este sitio?', a: 'La hoja y las pantallas de la app usan datos abiertos reales de un municipio, Lepaterique. Es una prueba, no un caso validado: todavía no se ha inspeccionado nada en campo. Nunca publicamos datos de hogares ni de personas.' },
      { q: '¿Reemplaza a un ingeniero o a un estudio técnico?', a: 'No. Es una herramienta de apoyo a la decisión. No sustituye el criterio ni la responsabilidad del ingeniero ni de la autoridad competente, y su tamizaje ambiental y su clasificación vial no son trámites legales.' },
      { q: '¿Es de código abierto y gratuito?', a: 'La intención es liberar el código y la metodología como código abierto para las municipalidades. El código se licencia bajo Apache 2.0 y la documentación bajo CC BY 4.0. Los datos de terceros conservan su propia licencia y los datos reales son de quien los levanta.' },
      { q: '¿Cuándo habrá escenarios?', a: 'El motor de escenarios todavía no existe. Depende de evidencia real de campo y no llamaremos predicciones a sus resultados hasta calibrarlos con reinspecciones.' },
      { q: '¿En qué se diferencia TrochaHN de Pavimentados?', a: 'Pavimentados, del Banco Interamericano de Desarrollo, detecta daños en caminos pavimentados a partir de video. TrochaHN apunta a los caminos de tierra y grava, que son la mayor parte de la red rural de Honduras, y va más allá de detectar: cada lectura cae en un tramo de 500 metros junto con quién depende de él y a qué clima se enfrenta, y el resultado es un orden de dónde actuar primero. No hemos comparado las dos herramientas y no afirmamos ser mejores.' },
      { q: '¿Dónde se está probando?', a: 'En Lepaterique, Francisco Morazán, con datos abiertos: 412 tramos y 178 km de caminos no pavimentados. Ningún tramo se ha inspeccionado en campo todavía; el levantamiento de campo está en preparación.' },
      { q: '¿Cómo puedo ayudar o donar?', a: 'Hoy son bienvenidas las recomendaciones, la revisión del método y el apoyo en especie: equipo de cómputo, ayuda con los recorridos de campo y con el procesamiento de imágenes. TrochaHN todavía no está constituido como organización y no tiene página de pago, así que escribe a '+SITE.email+' y acordamos una forma transparente de hacerlo.' },
      { q: '¿Quién está detrás?', a: 'Por ahora, una sola persona: una ingeniera civil hondureña con experiencia en SIG, proyectos y caminos rurales. TrochaHN todavía no está constituido como organización. Para revisar el método o colaborar, escribe a ' + SITE.email + '.' }
    ]
  },
  footer: {
    sheet: 'Hoja', edition: 'Edición', sources: 'Créditos de datos', contact: 'Contacto', site: 'Este sitio', rights: 'Todos los derechos reservados.',
    credits: [['Relieve', 'Copernicus DEM GLO-30', 'https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM'], ['Caminos y quebradas', '© colaboradores de OpenStreetMap · ODbL', 'https://www.openstreetmap.org/copyright'], ['Lugares', 'GeoNames · CC BY 4.0', 'https://www.geonames.org/']],
    about: 'Plataforma SIG en desarrollo para decidir dónde invertir en caminos rurales no pavimentados de Honduras.',
    disclaimer: 'TrochaHN es una herramienta de apoyo a la decisión en desarrollo. Su tamizaje ambiental y su clasificación vial no son trámites ni categorizaciones legales. Los resultados dependen de supuestos que no han sido validados y deben ser revisados por el ingeniero responsable antes de cualquier decisión.',
    logoNote: 'Logo pendiente.'
  }
};

export const CONTENT = { en, es };
