<script setup>
import { computed, onMounted, onUnmounted, reactive, shallowReactive, ref, watch } from 'vue'
import Map from 'ol/Map.js'
import View from 'ol/View.js'
import Feature from 'ol/Feature.js'
import Point from 'ol/geom/Point.js'
import Polygon from 'ol/geom/Polygon.js'
import LineString from 'ol/geom/LineString.js'
import MultiPoint from 'ol/geom/MultiPoint.js'
import MultiLineString from 'ol/geom/MultiLineString.js'
import Projection from 'ol/proj/Projection.js'
import VectorLayer from 'ol/layer/Vector.js'
import VectorSource from 'ol/source/Vector.js'
import ScaleLine from 'ol/control/ScaleLine.js'
import { defaults as controls } from 'ol/control/defaults.js'
import { defaults as interactions } from 'ol/interaction/defaults.js'
import { buffer, createEmpty, extend } from 'ol/extent.js'
import { Circle, Fill, RegularShape, Stroke, Style, Text } from 'ol/style.js'
import { datasetNames } from '../display'
import 'ol/ol.css'

const props = defineProps({ scene: Object, tracks: Array, spirals: Array, picking: Boolean, selection: Object, focusRequest: Object })
const emit = defineEmits(['select'])
const target = ref(null)
const layerPanel = ref(false)
const labels = ref(true)
const visible = reactive({ obstacles: true, fixes: true, navaids: true, runways: true, airport: true, nominal_turns: true, wind_spirals: true })
const cursor = ref('')
const resolution = ref(1)
const names = { ...datasetNames, airport: 'ARP', nominal_turns: '标称航迹', wind_spirals: '风螺旋构造' }
const colors = { obstacles: '#b1743d', fixes: '#447a9f', navaids: '#356f61', runways: '#526773', airport: '#95557d', nominal_turns: '#147e86', wind_spirals: '#7655a1' }
const features = shallowReactive({})
const layers = {}
let map, observer, highlight

const selectedFeature = computed(() => props.selection && features[`${props.selection.dataset}:${props.selection.id}`])
const selectedLabel = computed(() => selectedFeature.value?.get('label') ?? '')

function makeStyle(dataset, label, selected = false) {
  const color = selected ? '#d34f30' : colors[dataset]
  const stroke = new Stroke({ color, width: selected ? 2.5 : 1.4 })
  const fill = new Fill({ color: selected ? '#ffe4a9' : '#fdfdf9' })
  const marker = dataset === 'obstacles'
    ? new RegularShape({ points: 3, radius: selected ? 7 : 5, fill, stroke, declutterMode: 'none' })
    : dataset === 'navaids'
      ? new RegularShape({ points: 4, radius: selected ? 8 : 6, angle: Math.PI / 4, fill, stroke, declutterMode: 'none' })
      : new Circle({ radius: selected ? 6 : 3.5, fill, stroke, declutterMode: 'none' })
  return new Style({
    image: marker, stroke,
    fill: new Fill({ color: selected ? '#ffc99080' : '#8a9da67a' }),
    text: new Text({ text: label, font: '12px "Microsoft YaHei", sans-serif',
      offsetY: dataset === 'runways' ? -14 : -12,
      fill: new Fill({ color }), stroke: new Stroke({ color: '#ffffff', width: 3 }) }),
  })
}

function fitAirport() {
  const extent = createEmpty()
  for (const dataset of ['runways', 'airport']) extend(extent, layers[dataset].getSource().getExtent())
  map.getView().fit(buffer(extent, 1800), { padding: [40, 50, 40, 50] })
}

function trackStyle(feature, selected = false) {
  const color = selected ? '#d34f30' : colors[feature.get('dataset')]
  const geometry = feature.get('curveGeometry')
  const auxiliary = feature.get('auxGeometry')
  return [
    ...(auxiliary ? [new Style({ geometry: auxiliary, stroke: new Stroke({ color: '#9787af', width: 1.2, lineDash: [5, 4] }) })] : []),
    new Style({ geometry, stroke: new Stroke({ color: '#ffffffd9', width: 6 }) }),
    new Style({ geometry, stroke: new Stroke({ color, width: 2.5 }) }),
    new Style({ geometry: new MultiPoint(feature.get('keyPoints')),
      image: new Circle({ radius: 4, fill: new Fill({ color: '#ffffff' }), stroke: new Stroke({ color, width: 2 }) }) }),
  ]
}

function updateTracks() {
  const source = layers.nominal_turns.getSource()
  for (const feature of source.getFeatures()) delete features[feature.getId()]
  source.clear()
  for (const track of props.tracks) {
    const feature = new Feature({ geometry: new LineString(track.coordinates),
      dataset: 'nominal_turns', recordId: track.id, label: track.label, keyPoints: track.key_points })
    feature.setId(`nominal_turns:${track.id}`)
    features[feature.getId()] = feature
    source.addFeature(feature)
  }
  if (highlight) selectFeature()
}

function updateSpirals() {
  const source = layers.wind_spirals.getSource()
  for (const feature of source.getFeatures()) delete features[feature.getId()]
  source.clear()
  for (const spiral of props.spirals) {
    const auxiliary = [spiral.base_circle, spiral.start_edge, spiral.end_edge].filter(points => points !== null)
    const feature = new Feature({ geometry: new MultiLineString([spiral.coordinates, ...auxiliary]),
      curveGeometry: new LineString(spiral.coordinates), auxGeometry: new MultiLineString(auxiliary),
      dataset: 'wind_spirals', recordId: spiral.id, label: spiral.label, keyPoints: spiral.key_points })
    feature.setId(`wind_spirals:${spiral.id}`)
    features[feature.getId()] = feature
    source.addFeature(feature)
  }
  if (highlight) selectFeature()
}

function fitAll() {
  const extent = createEmpty()
  for (const layer of Object.values(layers)) {
    if (layer.getVisible()) extend(extent, layer.getSource().getExtent())
  }
  if (Number.isFinite(extent[0])) map.getView().fit(extent, { padding: [45, 70, 45, 70], maxZoom: 18 })
}

function selectFeature() {
  highlight.getSource().clear()
  const feature = selectedFeature.value
  if (feature && visible[props.selection.dataset]) highlight.getSource().addFeature(feature)
}

watch(visible, () => {
  for (const [dataset, layer] of Object.entries(layers)) layer.setVisible(visible[dataset])
  selectFeature()
})
watch(labels, () => Object.values(layers).forEach(layer => layer.changed()))
watch(() => props.selection, () => { if (map) selectFeature() })
watch(() => props.tracks, updateTracks)
watch(() => props.spirals, updateSpirals)
watch(() => props.focusRequest, request => {
  const feature = features[`${request.dataset}:${request.id}`]
  visible[request.dataset] = true
  map.updateSize()
  map.getView().fit(buffer(feature.getGeometry().getExtent(), 600), { padding: [40, 50, 40, 50] })
})

onMounted(() => {
  const projection = new Projection({ code: props.scene.frame.id, units: 'm',
    getPointResolution: resolution => resolution })
  for (const dataset of ['runways', 'obstacles', 'fixes', 'navaids', 'airport']) {
    const records = dataset === 'airport' ? [props.scene.arp] : props.scene[dataset]
    const recordsFeatures = records.map(record => {
      const feature = new Feature({
        geometry: dataset === 'runways' ? new Polygon([record.ring]) : new Point(record.xy),
        dataset, recordId: record.id, label: record.label,
      })
      feature.setId(`${dataset}:${record.id}`)
      features[feature.getId()] = feature
      feature.set('withLabel', makeStyle(dataset, record.label), true)
      feature.set('withoutLabel', makeStyle(dataset, ''), true)
      return feature
    })
    layers[dataset] = new VectorLayer({ source: new VectorSource({ features: recordsFeatures, wrapX: false }),
      declutter: true,
      style: (feature, resolution) => feature.get(labels.value && (resolution < 60 || ['navaids', 'airport'].includes(dataset)) ? 'withLabel' : 'withoutLabel'),
    })
  }
  layers.nominal_turns = new VectorLayer({ source: new VectorSource({ wrapX: false }), style: feature => trackStyle(feature) })
  layers.wind_spirals = new VectorLayer({ source: new VectorSource({ wrapX: false }), style: feature => trackStyle(feature) })
  updateTracks()
  updateSpirals()
  highlight = new VectorLayer({ source: new VectorSource({ wrapX: false }),
    style: feature => ['nominal_turns', 'wind_spirals'].includes(feature.get('dataset')) ? trackStyle(feature, true) : makeStyle(feature.get('dataset'), feature.get('label'), true) })
  map = new Map({ target: target.value, layers: [...Object.values(layers), highlight],
    view: new View({ projection, center: [0, 0], resolution: 20, minResolution: 0.1, maxResolution: 2000, enableRotation: false }),
    controls: controls({ rotate: false, attribution: false, zoomOptions: { zoomInTipLabel: '放大', zoomOutTipLabel: '缩小' } }).extend([new ScaleLine({ units: 'metric' })]),
    interactions: interactions({ altShiftDragRotate: false, pinchRotate: false }),
  })
  map.on('singleclick', event => {
    const feature = map.forEachFeatureAtPixel(event.pixel, feature => feature,
      { hitTolerance: 6, layerFilter: layer => layer !== highlight && (!props.picking || (layer !== layers.nominal_turns && layer !== layers.wind_spirals)) })
    if (feature) emit('select', { dataset: feature.get('dataset'), id: feature.get('recordId') })
  })
  map.on('pointermove', event => {
    cursor.value = `E ${event.coordinate[0].toFixed(1)}  N ${event.coordinate[1].toFixed(1)} m`
    target.value.style.cursor = map.hasFeatureAtPixel(event.pixel,
      { hitTolerance: 6, layerFilter: layer => layer !== highlight && (!props.picking || (layer !== layers.nominal_turns && layer !== layers.wind_spirals)) }) ? 'pointer' : 'grab'
  })
  map.on('moveend', () => { resolution.value = map.getView().getResolution() })
  observer = new ResizeObserver(() => map.updateSize())
  observer.observe(target.value)
  fitAirport()
  selectFeature()
})
onUnmounted(() => { observer.disconnect(); map.dispose() })
</script>

<template>
  <section class="design-map" aria-label="设计图面">
    <div class="map-toolbar">
      <button @click="fitAirport">机场范围</button><button @click="fitAll">全部可见数据</button>
      <span class="map-selected">{{ selectedLabel }}</span>
      <button class="layers-toggle" :aria-expanded="layerPanel" @click="layerPanel = !layerPanel">图层</button>
    </div>
    <div class="map-container">
      <div ref="target" class="map-canvas" tabindex="0" aria-label="地图，可拖动平移和滚轮缩放" :data-resolution="resolution"></div>
      <div class="north-arrow" aria-label="网格北">N<span>↑</span></div>
      <div v-if="layerPanel" class="layer-panel" aria-label="图层显隐">
        <label v-for="(name, dataset) in names" :key="dataset"><input v-model="visible[dataset]" type="checkbox" />
          <span class="legend-mark" :style="{ background: colors[dataset] }"></span>{{ name }}</label>
        <label class="label-switch"><input v-model="labels" type="checkbox" />标注</label>
      </div>
    </div>
    <footer class="map-footer"><span title="ARP 为原点；WGS84 为开发展示假定，未确认资料原始大地基准">ARP 局部平面 · m</span><span>{{ cursor }}</span></footer>
  </section>
</template>
