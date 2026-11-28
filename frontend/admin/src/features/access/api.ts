import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isCount, isId, pageQuery, readPage, readRows } from '../../shared/http/pages'

export type Definition = { id: number; key: string; title: string; description: string | null; active: boolean }
export type DefinitionFilter = { title: string; active: string }
export type DefinitionInput = { key: string; title: string; description: string | null; is_active: boolean }
export type OperatorInput = { first_name: string; last_name: string; mobile: string; email: string | null; is_active: boolean }
type OperatorCreate = OperatorInput & { role_id: number; password: string | null }

function readDefinition(data: unknown): Definition {
  if (!isRecord(data) || !isId(data.id) || typeof data.key !== 'string' || typeof data.title !== 'string'
    || (data.description !== null && typeof data.description !== 'string') || typeof data.is_active !== 'boolean') throw new AdminHttpError(502)
  return { id: data.id, key: data.key, title: data.title, description: data.description, active: data.is_active }
}
function readOperator(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || !isId(data.role_id) || typeof data.first_name !== 'string' || typeof data.last_name !== 'string'
    || typeof data.mobile !== 'string' || (data.email !== null && typeof data.email !== 'string')
    || typeof data.is_active !== 'boolean' || typeof data.is_super_admin !== 'boolean') throw new AdminHttpError(502)
  return { id: data.id, roleId: data.role_id, first: data.first_name, last: data.last_name, mobile: data.mobile, email: data.email, active: data.is_active, owner: data.is_super_admin }
}
function readAssignment(data: unknown) {
  if (!isRecord(data) || !isId(data.scope_id) || !isCount(data.permissions) || data.permissions > 15) throw new AdminHttpError(502)
  return { scopeId: data.scope_id, mask: data.permissions }
}
function json(method: 'POST' | 'PATCH' | 'DELETE', body: object, signal: AbortSignal): RequestInit {
  return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal }
}
function definitions(request: AdminRequest, path: '/roles' | '/scopes') {
  return {
    async list(filter: DefinitionFilter, page: number, signal: AbortSignal) {
      const query = pageQuery(page)
      if (filter.title) query.set('title', filter.title)
      if (filter.active !== 'all') query.set('is_active', filter.active)
      return readPage(await request(`${path}?${query}`, { signal }), readDefinition)
    },
    async get(id: number, signal: AbortSignal) {
      return readDefinition((await request(`${path}/${id}`, { signal })).data)
    },
    async create(input: DefinitionInput, signal: AbortSignal) {
      return readDefinition((await request(path, json('POST', input, signal))).data)
    },
    async update(id: number, { title, description, is_active }: DefinitionInput, signal: AbortSignal) {
      return readDefinition((await request(`${path}/${id}`, json('PATCH', { title, description, is_active }, signal))).data)
    },
    async remove(id: number, signal: AbortSignal) {
      await request(`${path}/${id}`, { method: 'DELETE', signal })
    },
  }
}
export function createAccessGateway(request: AdminRequest) {
  return {
    roles: definitions(request, '/roles'),
    scopes: definitions(request, '/scopes'),
    async operators(q: string, page: number, signal: AbortSignal) {
      const query = pageQuery(page)
      if (q) query.set('q', q)
      return readPage(await request(`/users?${query}`, { signal }), readOperator)
    },
    async operator(id: number, signal: AbortSignal) {
      return readOperator((await request(`/users/${id}`, { signal })).data)
    },
    async createOperator(input: OperatorCreate, signal: AbortSignal) {
      return readOperator((await request('/users', json('POST', input, signal))).data)
    },
    async updateOperator(id: number, input: OperatorInput, signal: AbortSignal) {
      return readOperator((await request(`/users/${id}`, json('PATCH', input, signal))).data)
    },
    async setRole(id: number, roleId: number, signal: AbortSignal) {
      return readOperator((await request(`/users/${id}/role`, json('PATCH', { role_id: roleId }, signal))).data)
    },
    async removeOperator(id: number, signal: AbortSignal) {
      await request(`/users/${id}`, { method: 'DELETE', signal })
    },
    async assignments(role: number, page: number, signal: AbortSignal) {
      return readPage(await request(`/roles/${role}/scopes?${pageQuery(page)}`, { signal }), readAssignment)
    },
    async assign(role: number, scope: number, permissions: number, signal: AbortSignal) {
      return readAssignment((await request(`/roles/${role}/scopes`, json('POST', { scope_id: scope, permissions }, signal))).data)
    },
    async updateAssignment(role: number, scope: number, permissions: number, signal: AbortSignal) {
      return readAssignment((await request(`/roles/${role}/scopes`, json('PATCH', { scope_id: scope, permissions }, signal))).data)
    },
    async removeAssignment(role: number, scope: number, signal: AbortSignal) {
      await request(`/roles/${role}/scopes`, json('DELETE', { scope_id: scope }, signal))
    },
    async saveAssignments(role: number, operation: 'POST' | 'PATCH', scopes: number[], permissions: number, signal: AbortSignal) {
      const items = scopes.map(scope_id => ({ scope_id, permissions }))
      const { data } = await request(`/roles/${role}/scopes/batch`, json(operation, { items }, signal))
      return readRows(data, readAssignment)
    },
  }
}
export type AccessGateway = ReturnType<typeof createAccessGateway>
export type DefinitionGateway = ReturnType<typeof definitions>
export type Operator = ReturnType<typeof readOperator>
export type PermissionAssignment = ReturnType<typeof readAssignment>
