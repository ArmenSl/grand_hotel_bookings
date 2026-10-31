import React, { useEffect, useState } from 'react'
import { api, getList, extractItems, unwrapResponse } from '../api'

const emptyForm = { name: '', price: '' }

function AmenityList() {
  const [items, setItems] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [editingId, setEditingId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await getList('/amenity/')
      setItems(extractItems(data, ['amenity']))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const onChange = (e) => {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  const resetForm = () => {
    setForm(emptyForm)
    setEditingId(null)
    setMessage('')
    setError('')
  }

  const onSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setMessage('')
    const payload = {
      name: form.name,
      price: Number(form.price),
    }
    try {
      if (editingId) {
        await api.put(`/amenity/${editingId}/`, payload)
        setMessage('Amenity updated successfully.')
      } else {
        await api.post('/amenity/', payload)
        setMessage('Amenity created successfully.')
      }
      resetForm()
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  const onEdit = (item) => {
    const entity = unwrapResponse(item) || item
    setEditingId(entity.id)
    setForm({
      name: entity.name || '',
      price: entity.price ?? '',
    })
    setMessage('')
    setError('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const onDelete = async (id) => {
    if (!window.confirm('Delete this amenity?')) return
    setError('')
    setMessage('')
    try {
      await api.del(`/amenity/${id}/`)
      setMessage('Amenity deleted successfully.')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1 className="page-title">Amenities</h1>
          <p className="page-subtitle">Manage amenities and pricing</p>
        </div>
      </header>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">{editingId ? 'Edit Amenity' : 'New Amenity'}</h2>
        </div>
        <div className="card-body">
          {error && <div className="alert alert-error">{error}</div>}
          {message && <div className="alert alert-success">{message}</div>}
          <form onSubmit={onSubmit}>
            <div className="form-grid">
              <div className="form-field">
                <label htmlFor="name">Name</label>
                <input id="name" name="name" value={form.name} onChange={onChange} required />
              </div>
              <div className="form-field">
                <label htmlFor="price">Price</label>
                <input id="price" name="price" type="number" step="0.01" value={form.price} onChange={onChange} required />
              </div>
            </div>
            <div className="form-actions">
              {editingId && (
                <button type="button" className="btn btn-ghost" onClick={resetForm}>
                  Cancel
                </button>
              )}
              <button type="submit" className="btn btn-primary">
                {editingId ? 'Save changes' : 'Create Amenity'}
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Amenity List</h2>
        </div>
        <div className="card-body">
          {loading && <div className="empty-state">Loading amenities...</div>}
          {!loading && items.length === 0 && <div className="empty-state">No amenities yet. Create one above.</div>}
          {!loading && items.length > 0 && (
            <div className="table-wrapper">
              <table className="table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Price</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((raw) => {
                    const item = unwrapResponse(raw) || raw
                    return (
                      <tr key={item.id}>
                        <td>{item.id}</td>
                        <td>{item.name}</td>
                        <td>${Number(item.price).toFixed(2)}</td>
                        <td>
                          <div className="actions">
                            <button className="btn btn-success" onClick={() => onEdit(raw)}>
                              Edit
                            </button>
                            <button className="btn btn-danger" onClick={() => onDelete(item.id)}>
                              Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </section>
  )
}

export default AmenityList
