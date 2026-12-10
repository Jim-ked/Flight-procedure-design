<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import Overlay from 'ol/Overlay.js'
import Map from 'ol/Map.js'
import View from 'ol/View.js'
import Feature from 'ol/Feature.js'
import Point from 'ol/geom/Point.js'
import Polygon from 'ol/geom/Polygon.js'
import LineString from 'ol/geom/LineString.js'
import MultiLineString from 'ol/geom/MultiLineString.js'
import Projection from 'ol/proj/Projection.js'
import VectorLayer from 'ol/layer/Vector.js'
import VectorSource from 'ol/source/Vector.js'
import ScaleLine from 'ol/control/ScaleLine.js'
import { defaults as controls } from 'ol/control/defaults.js'
import { defaults as interactions } from 'ol/interaction/defaults.js'
import { buffer, createEmpty, extend } from 'ol/extent.js'
import { Circle, Fill, RegularShape, Stroke, Style, Text } from 'ol/style.js'
import 'ol/ol.css'

const props = defineProps({ scene: Object, layers: Array, settings: Object, viewId: String,
  picking: Boolean, drawingPointPick: Boolean, drawingPositions: Array,
  selection: Object, focusRequest: Object, preview: Object, drawingPreview: Object })
const emit = defineEmits(['select'])
const target = ref(null), previewMarker = ref(null)
const cursor = ref('')
const resolution = ref(1)
let map, observer, highlight, previewOverlay, drawingPreviewLayer, drawingPositionLayer
let drawingLayers = []

function showDrawingPositions() {
  if (!drawingPositionLayer) return
  const source = drawingPositionLayer.getSource()
  source.clear()
  source.addFeatures(props.drawingPositions.map(xy => new Feature(new Point(xy))))
}
watch(() => props.drawingPositions, showDrawingPositions, { deep: true })

function pointMarkers(feature, stroke, color) {
  const white = new Fill({ color: '#ffffff' })
  const circle = radius => new Circle({ radius, fill: white, stroke, declutterMode: 'none' })
  const dataset = feature.get('dataset')
  if (dataset === 'chart_points' && ['fix', 'departure_tp'].includes(feature.get('positionKind'))) {
    const passing = feature.get('passing'), reporting = feature.get('reporting')
    if (!reporting) return [circle(3)]
    const fill = reporting === 'compulsory' ? new Fill({ color }) : white
    if (!passing) return [new RegularShape({ points: 3, radius: 7, fill, stroke, declutterMode: 'none' })]
    const star = new RegularShape({ points: 4, radius: 8, radius2: 4.7, fill, stroke, declutterMode: 'none' })
    return [...(passing === 'fly_over' ? [circle(10)] : []), star, circle(4.2)]
  }
  if (dataset === 'obstacles') return [new RegularShape({ points: 3, radius: 5, fill: white, stroke, declutterMode: 'none' })]
  return [circle(dataset === 'navaids' || dataset === 'airport' ? 5 : 3)]
}

function style(feature, selected = false) {
  const config = props.settings.layers[feature.get('layerId')]
  const color = selected ? '#d88119' : config.color
  const stroke = new Stroke({ color, width: selected ? 2.5 : 1.4 })
  const markers = pointMarkers(feature, stroke, color)
  const label = config.labels && resolution.value < 100 ? [feature.get('label'), feature.get('annotation')].filter(Boolean).join('\n') : ''
  const main = new Style({ image: markers.at(-1), stroke, fill: new Fill({ color: color + '40' }),
    text: new Text({ text: label, font: '12px "Microsoft YaHei", sans-serif', offsetY: feature.get('annotation') ? -28 : -18,
      fill: new Fill({ color: '#344956' }), stroke: new Stroke({ color: '#fff', width: 3 }) }),
    geometry: feature.get('mainGeometry') || feature.getGeometry(),
  })
  const auxiliary = feature.get('auxGeometry')
  const toleranceLabel = feature.get('dataset') === 'vor_tolerances'
    ? new Style({ geometry: auxiliary, text: main.getText() }) : null
  if (toleranceLabel) main.setText(undefined)
  return [
    ...(auxiliary ? [new Style({ geometry: auxiliary, stroke: new Stroke({ color, width: 1, lineDash: [5, 4] }) })] : []),
    ...markers.slice(0, -1).map(image => new Style({ image })), main,
    ...(toleranceLabel ? [toleranceLabel] : []),
  ]
}
function rebuild() {
  if (!map) return
  highlight.getSource().clear()
  for (const layer of drawingLayers) map.removeLayer(layer)
  drawingLayers = props.layers.slice().reverse().map(definition => {
    const features = [...definition.items, ...(definition.outlines || [])].map(item => {
      let geometry, mainGeometry, auxGeometry
      if (definition.dataset === 'runways' && item.ring) geometry = new Polygon([item.ring])
      else if (['nominal_turns', 'leg_tracks'].includes(definition.dataset)) geometry = new LineString(item.coordinates)
      else if (definition.dataset === 'vor_tolerances') {
        mainGeometry = new MultiLineString(item.boundaries)
        auxGeometry = new LineString(item.reference_axis)
        geometry = new MultiLineString([...item.boundaries, item.reference_axis])
      }
      else if (definition.dataset === 'wind_spirals') {
        const lines = [item.base_circle, item.start_edge, item.end_edge].filter(value => value !== null)
        mainGeometry = new LineString(item.coordinates)
        auxGeometry = new MultiLineString(lines)
        geometry = new MultiLineString([item.coordinates, ...lines])
      } else geometry = new Point(item.xy)
      return new Feature({ geometry, mainGeometry, auxGeometry, id: item.id, label: item.label,
        positionKind: item.positionKind, passing: item.passing, reporting: item.reporting, annotation: item.annotation,
        reference: item.reference, chartId: definition.chartId, procedureId: item.procedureId ?? definition.procedureId, dataset: definition.dataset, layerId: definition.id })
    })
    const layer = new VectorLayer({ source: new VectorSource({ features, wrapX: false }), declutter: true,
      visible: props.settings.layers[definition.id].visible, style: feature => style(feature) })
    layer.set('definitionId', definition.id)
    layer.set('dataset', definition.dataset)
    map.addLayer(layer)
    return layer
  })
  highlight.setZIndex(100)
  selectFeature()
}
function selectedFeatures(selection) {
  return drawingLayers.flatMap(layer => layer.getVisible() ? layer.getSource().getFeatures().filter(feature =>
    feature.get('dataset') === selection?.dataset && (selection.ids ? selection.ids.includes(feature.get('id')) : feature.get('id') === selection.id)) : [])
}
function selectFeature() {
  if (!highlight) return
  highlight.getSource().clear()
  highlight.getSource().addFeatures(selectedFeatures(props.selection))
}
function fitAll() {
  const extent = createEmpty()
  for (const layer of drawingLayers) if (layer.getVisible()) extend(extent, layer.getSource().getExtent())
  if (Number.isFinite(extent[0])) map.getView().fit(extent, { padding: [40, 45, 40, 45], maxZoom: 18 })
}
function fitAirport() {
  const extent = createEmpty()
  extend(extent, new Point(props.scene.arp.xy).getExtent())
  for (const runway of props.scene.runways) extend(extent, new Polygon([runway.ring]).getExtent())
  map.getView().fit(buffer(extent, 1800), { padding: [30, 30, 30, 30] })
}
function fitLayer(id) {
  const layer = drawingLayers.find(layer => layer.get('definitionId') === id)
  map.getView().fit(buffer(layer.getSource().getExtent(), 600), { padding: [35, 40, 35, 40] })
}
function fitPreview() {
  map.updateSize()
  if (props.preview) map.getView().fit(buffer(new Point(props.preview.xy).getExtent(), 600), { padding: [35, 40, 35, 40] })
}
function showDrawingPreview() {
  if (!drawingPreviewLayer) return
  const source = drawingPreviewLayer.getSource()
  source.clear()
  if (!props.drawingPreview) return
  const geometry = props.drawingPreview.geometry
  const vor = props.drawingPreview.kind === 'vor'
  const lines = vor ? geometry.lines : [geometry.coordinates, ...[geometry.base_circle, geometry.start_edge, geometry.end_edge].filter(Boolean)]
  source.addFeatures(lines.map((line, index) => {
    const feature = new Feature({ geometry: new LineString(line) })
    const auxiliary = vor ? index === 0 : index > 0
    feature.setStyle(new Style({ stroke: new Stroke({ color: vor && auxiliary ? '#637483' : '#b66b00', width: auxiliary ? 1 : 2, lineDash: auxiliary ? [3, 5] : [8, 4] }) }))
    return feature
  }))
}
function fitDrawingPreview() {
  map.updateSize()
  map.getView().fit(buffer(drawingPreviewLayer.getSource().getExtent(), 300), { padding: [35, 40, 35, 40] })
}
watch(() => props.drawingPreview, showDrawingPreview)
watch(() => props.preview, value => previewOverlay?.setPosition(value?.xy), { flush: 'post' })
function getCamera() { return { center: map.getView().getCenter(), resolution: map.getView().getResolution() } }
function restoreView() {
  if (!map) return
  map.updateSize()
  const camera = props.settings.camera
  if (camera) { map.getView().setCenter(camera.center); map.getView().setResolution(camera.resolution) }
  else if (props.viewId !== 'project') {
    const points = props.layers.filter(layer => layer.dataset === 'chart_points').flatMap(layer => layer.items)
    if (points.length) {
      const extent = createEmpty()
      for (const point of points) extend(extent, new Point(point.xy).getExtent())
      map.getView().fit(buffer(extent, 1200), { padding: [35, 40, 35, 40] })
    } else fitAirport()
  } else fitAirport()
}
watch(() => props.layers, rebuild)
watch(() => props.viewId, restoreView, { flush: 'post' })
watch(() => props.selection, selectFeature)
watch(() => props.settings.layers, () => {
  for (const layer of drawingLayers) {
    const config = props.settings.layers[layer.get('definitionId')]
    if (config) { layer.setVisible(config.visible); layer.changed() }
  }
  selectFeature()
}, { deep: true })
watch(() => props.focusRequest, request => {
  if (!map || !request) return
  const features = selectedFeatures(request)
  if (!features.length) return
  const extent = createEmpty()
  for (const feature of features) extend(extent, feature.getGeometry().getExtent())
  map.getView().fit(buffer(extent, 600), { padding: [35, 40, 35, 40] })
})
onMounted(() => {
  const projection = new Projection({ code: props.scene.frame.id, units: 'm', getPointResolution: value => value })
  highlight = new VectorLayer({ source: new VectorSource(), style: feature => style(feature, true) })
  drawingPreviewLayer = new VectorLayer({ source: new VectorSource(), zIndex: 110 })
  drawingPositionLayer = new VectorLayer({ source: new VectorSource(), zIndex: 120,
    style: new Style({ image: new Circle({ radius: 4, fill: new Fill({ color: '#ffffff' }), stroke: new Stroke({ color: '#d47900', width: 2 }) }) }),
  })
  showDrawingPositions()
  map = new Map({ target: target.value, layers: [highlight, drawingPreviewLayer, drawingPositionLayer],
    view: new View({ projection, center: [0, 0], resolution: 20, minResolution: 0.1, maxResolution: 2000, enableRotation: false }),
    controls: controls({ rotate: false, attribution: false }).extend([new ScaleLine({ units: 'metric' })]),
    interactions: interactions({ altShiftDragRotate: false, pinchRotate: false }),
  })
  previewOverlay = new Overlay({ element: previewMarker.value, positioning: 'center-center', stopEvent: false })
  map.addOverlay(previewOverlay)
  previewOverlay.setPosition(props.preview?.xy)
  showDrawingPreview()
  rebuild()
  map.on('singleclick', event => {
    const feature = map.forEachFeatureAtPixel(event.pixel, feature =>
      props.picking && ['nominal_turns', 'wind_spirals', 'leg_tracks', 'vor_tolerances'].includes(feature.get('dataset')) ? undefined : feature,
    { hitTolerance: 6, layerFilter: layer => layer !== drawingPreviewLayer && layer !== drawingPositionLayer })
    if (feature) emit('select', { dataset: feature.get('dataset'), id: feature.get('id'), reference: feature.get('reference'), chartId: feature.get('chartId'), procedureId: feature.get('procedureId') })
    else if (props.drawingPointPick) emit('select', { reference: { kind: 'grid_point', xy: event.coordinate } })
  })
  map.on('pointermove', event => { cursor.value = `E ${event.coordinate[0].toFixed(1)}  N ${event.coordinate[1].toFixed(1)} m` })
  map.on('moveend', () => { resolution.value = map.getView().getResolution() })
  observer = new ResizeObserver(() => map.updateSize())
  observer.observe(target.value)
  restoreView()
})
onUnmounted(() => { observer.disconnect(); map.dispose() })
defineExpose({ fitAll, fitAirport, fitLayer, fitPreview, fitDrawingPreview, getCamera })
</script>
<template>
  <section class="design-map" aria-label="设计图面">
    <div class="map-container">
      <div ref="target" class="map-canvas" :class="{ 'picking-position': drawingPointPick }" tabindex="0" aria-label="地图，可拖动平移和滚轮缩放" :data-resolution="resolution" :data-selected-count="selection?.ids?.length ?? (selection ? 1 : 0)" />
      <div ref="previewMarker" class="tp-preview-marker" aria-label="TP 图面预览"><span>TP（预览）</span></div>
      <div class="north-arrow" aria-label="格网北">GN<span>↑</span></div>
    </div>
    <footer class="map-footer"><span>{{ scene.frame.name }} · {{ scene.frame.id }} · m</span><span v-if="drawingPreview" role="status">{{ { nominal: '标称航迹预览', spiral: '风螺旋预览', vor: 'VOR 角容差预览' }[drawingPreview.kind] }}</span><span>{{ cursor }}</span></footer>
  </section>
</template>

<style scoped>
.picking-position { cursor: crosshair; }
.tp-preview-marker { width: 10px; height: 10px; box-sizing: border-box; border: 2px solid #d47900; border-radius: 50%; background: white; pointer-events: none; }
.tp-preview-marker span { position: absolute; bottom: 14px; left: 50%; transform: translateX(-50%); white-space: nowrap; color: #854d00; background: #fffffff0; padding: 1px 3px; font-size: 12px; }
</style>
