export function pointUseDraft(use) {
  return {
    role: use?.role ?? 'waypoint', passing: use?.passing ?? '', reporting: use?.reporting ?? '',
    annotation: use?.annotation ?? '', altitude: use?.constraints.altitude?.value_m ?? '',
    relation: use?.constraints.altitude?.relation ?? 'at', speed: use?.constraints.max_ias_kt ?? '',
  }
}

export function pointUseInput(draft) {
  return {
    role: draft.role, passing: draft.passing || null, reporting: draft.reporting || null,
    annotation: draft.annotation,
    constraints: {
      altitude: draft.altitude === '' ? null : { value_m: Number(draft.altitude), relation: draft.relation },
      max_ias_kt: draft.speed === '' ? null : Number(draft.speed),
    },
  }
}
