import React, { useEffect, useState } from 'react'
import { api, getList, extractItems, unwrapResponse } from '../api'

const emptyForm = { number: '', price_per_night: '', type: 'Single', hotel: '' }

function RoomList() {
  const [items, setItems] = useState([])
  const [hotels, setHotels] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [editingId, setEditingId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [roomsData, hotelsData] = await Promise.all([
        getList('/room/'),
        getList('/hotel/'),
      ])
      setItems(extractItems(roomsData, ['room']))
      setHotels(extractItems(hotelsData, ['hotel']))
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
      number: form.number,
      price_per_night: Number(form.price_per_night),
      type: form.type,
      hotel: Number(form.hotel),
    }
    try {
      if (editingId) {
        await api.put(`/room/${editingId}/`, payload)
        setMessage('Room updated successfully.')
      } else {
        await api.post('/room/', payload)
        setMessage('Room created successfully.')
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
      number: entity.number || '',
      price_per_night: entity.price_per_night ?? '',
      type: entity.type || 'Single',
      hotel: entity.hotel_id ?? '',
    })
    setMessage('')
    setError('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const onDelete = async (id) => {
    if (!window.confirm('Delete this room?')) return
    setError('')
    setMessage('')
    try {
      await api.del(`/room/${id}/`)
      setMessage('Room deleted successfully.')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1 className="page-title">Rooms</h1>
          <p className="page-subtitle">Manage rooms by hotel and room type</p>
        </div>
      </header>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">{editingId ? 'Edit Room' : 'New Room'}</h2>
        </div>
        <div className="card-body">
          {error && <div className="alert alert-error">{error}</div>}
          {message && <div className="alert alert-success">{message}</div>}
          <form onSubmit={onSubmit}>
            <div className="form-grid">
              <div className="form-field">
                <label htmlFor="number">Room Number</label>
                <input id="number" name="number" value={form.number} onChange={onChange} required />
              </div>
              <div className="form-field">
                <label htmlFor="price_per_night">Price per Night</label>
                <input id="price_per_night" name="price_per_night" type="number" step="0.01" value={form.price_per_night} onChange={onChange} required />
              </div>
              <div className="form-field">
                <label htmlFor="type">Type</label>
                <select id="type" name="type" value={form.type} onChange={onChange}>
                  <option value="Single">Single</option>
                  <option value="Double">Double</option>
                  <option value="Suite">Suite</option>
                </select>
              </div>
              <div className="form-field">
                <label htmlFor="hotel">Hotel</label>
                <select id="hotel" name="hotel" value={form.hotel} onChange={onChange} required>
                  <option value="">Select hotel</option>
                  {hotels.map((h) => {
                    const hotel = unwrapResponse(h) || h
                    return (
                      <option key={hotel.id} value={hotel.id}>
                        {hotel.name} (#{hotel.id})
                      </option>
                    )
                  })}
                </select>
              </div>
            </div>
            <div className="form-actions">
              {editingId && (
                <button type="button" className="btn btn-ghost" onClick={resetForm}>
                  Cancel
                </button>
              )}
              <button type="submit" className="btn btn-primary">
                {editingId ? 'Save changes' : 'Create Room'}
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Room List</h2>
        </div>
        <div className="card-body">
          {loading && <div className="empty-state">Loading rooms...</div>}
          {!loading && items.length === 0 && <div className="empty-state">No rooms yet. Create one above.</div>}
          {!loading && items.length > 0 && (
            <div className="table-wrapper">
              <table className="table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Number</th>
                    <th>Type</th>
                    <th>Price/Night</th>
                    <th>Hotel ID</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((raw) => {
                    const item = unwrapResponse(raw) || raw
                    return (
                      <tr key={item.id}>
                        <td>{item.id}</td>
                        <td>{item.number}</td>
                        <td>{item.type}</td>
                        <td>${Number(item.price_per_night).toFixed(2)}</td>
                        <td>{item.hotel_id}</td>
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

export default RoomList
