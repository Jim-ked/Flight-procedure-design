const types = [{ description: '飞行程序设计项目', accept: { 'application/json': ['.fpd.json', '.json'] } }]

export async function pickProjectFile(saving = false) {
  if (!window.showOpenFilePicker || !window.showSaveFilePicker) throw new Error('请使用支持本地文件选择的 Edge 或 Chrome 浏览器。')
  try {
    return saving ? await window.showSaveFilePicker({ types, id: 'fpd-project' })
      : (await window.showOpenFilePicker({ types, id: 'fpd-project', multiple: false }))[0]
  } catch (error) {
    if (error.name === 'AbortError') return null
    throw error
  }
}

export async function permitWrite(handle) {
  if (await handle.queryPermission({ mode: 'readwrite' }) === 'granted') return
  if (await handle.requestPermission({ mode: 'readwrite' }) !== 'granted') throw new Error('未获得项目文件的写入权限。')
}

export async function writeProjectFile(handle, content) {
  const writer = await handle.createWritable()
  try {
    await writer.write(content)
  } catch (error) {
    await writer.abort()
    throw error
  }
  await writer.close()
}

export async function projectFileHandle(projectId, handle) {
  const db = await new Promise((resolve, reject) => {
    const request = indexedDB.open('fpd-project-files', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('handles')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
  try {
    return await new Promise((resolve, reject) => {
      const writing = handle !== undefined
      const transaction = db.transaction('handles', writing ? 'readwrite' : 'readonly')
      const store = transaction.objectStore('handles')
      const request = writing ? store.put(handle, projectId) : store.get(projectId)
      transaction.oncomplete = () => resolve(request.result)
      transaction.onabort = () => reject(transaction.error)
    })
  } finally { db.close() }
}
