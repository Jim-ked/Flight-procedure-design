from fpd.model.data import Airport, Datasets
from fpd.spatial.project_projection import ProjectProjection


class ProjectGrid:
    """Project data projected together; drawing consumers share these exact XY values."""

    def __init__(self, airport: Airport, data: Datasets):
        self.projection = ProjectProjection(airport.arp)
        project = self.projection.project
        self.arp = project(airport.arp)
        self.points = {
            kind: {record.id: project(record.position) for record in records}
            for kind, records in (
                ("fix", data.fixes), ("navaid", data.navaids), ("obstacle", data.obstacles),
            )
        }
        self.runways = {
            runway.id: {position.id: project(position.position) for position in runway.positions}
            for runway in data.runways
        }
