import { isRecord } from '../../shared/http/admin'

function vectorLayers(value: unknown): boolean {
  return Array.isArray(value) && value.every(layer =>
    isRecord(layer) && (layer.ty === 0 || layer.ty === 3 || layer.ty === 4),
  )
}

export async function decodeTGS(file: Blob): Promise<Record<string, unknown>> {
  const limit = 4 * 1024 * 1024
  let size = 0
  const decoded = file.stream()
    .pipeThrough(new DecompressionStream('gzip'))
    .pipeThrough(new TransformStream<Uint8Array, Uint8Array>({
      transform(chunk, controller) {
        size += chunk.byteLength
        if (size > limit) controller.error(new Error('Telegram animation is too large'))
        else controller.enqueue(chunk)
      },
    }))
  const data: unknown = await new Response(decoded).json()
  if (!isRecord(data) || !vectorLayers(data.layers)
    || typeof data.w !== 'number' || data.w < 1 || data.w > 512
    || typeof data.h !== 'number' || data.h < 1 || data.h > 512
    || typeof data.fr !== 'number' || data.fr < 1 || data.fr > 60
    || typeof data.ip !== 'number' || typeof data.op !== 'number' || data.op <= data.ip
    || data.op - data.ip > 180 || data.fonts !== undefined
    || (data.assets !== undefined && (!Array.isArray(data.assets) || !data.assets.every(asset =>
      isRecord(asset) && asset.u === undefined && asset.p === undefined && vectorLayers(asset.layers),
    )))) {
    throw new Error('Invalid Telegram vector animation')
  }
  return data
}
