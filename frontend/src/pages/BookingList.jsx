import React, { useEffect, useState } from 'react'
import { api, getList, extractItems, unwrapResponse } from '../api'

const emptyForm = { check_in: '', check_out: '', status: 'Pending', guest: '', room: '' }

function BookingList() {
  const [items, setItems] = useState([])
  const [guests, setGuests] = useState([])
  const [rooms, setRooms] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [editingId, setEditingId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [bookingsData, guestsData, roomsData] = await Promise.all([
        getList('/booking/'),
        getList('/guest/'),
        getList('/room/'),
      ])
      setItems(extractItems(bookingsData, ['booking']))
      setGuests(extractItems(guestsData, ['guest']))
      setRooms(extractItems(roomsData, ['room']))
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
      check_in: form.check_in,
      check_out: form.check_out,
      status: form.status,
      guest: Number(form.guest),
      room: Number(form.room),
    }
    try {
      if (editingId) {
        await api.put(`/booking/${editingId}/`, payload)
        setMessage('Booking updated successfully.')
      } else {
        await api.post('/booking/', payload)
        setMessage('Booking created successfully.')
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
      check_in: entity.check_in || '',
      check_out: entity.check_out || '',
      status: entity.status || 'Pending',
      guest: entity.guest_id ?? '',
      room: entity.room_id ?? '',
    })
    setMessage('')
    setError('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const onDelete = async (id) => {
    if (!window.confirm('Delete this booking?')) return
    setError('')
    setMessage('')
    try {
      await api.del(`/booking/${id}/`)
      setMessage('Booking deleted successfully.')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1 className="page-title">Bookings</h1>
          <p className="page-subtitle">Manage reservations and status</p>
        </div>
      </header>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">{editingId ? 'Edit Booking' : 'New Booking'}</h2>
        </div>
        <div className="card-body">
          {error && <div className="alert alert-error">{error}</div>}
          {message && <div className="alert alert-success">{message}</div>}
          <form onSubmit={onSubmit}>
            <div className="form-grid">
              <div className="form-field">
                <label htmlFor="check_in">Check In</label>
                <input id="check_in" name="check_in" type="date" value={form.check_in} onChange={onChange} required />
              </div>
              <div className="form-field">
                <label htmlFor="check_out">Check Out</label>
                <input id="check_out" name="check_out" type="date" value={form.check_out} onChange={onChange} required />
              </div>
              <div className="form-field">
                <label htmlFor="status">Status</label>
                <select id="status" name="status" value={form.status} onChange={onChange}>
                  <option value="Pending">Pending</option>
                  <option value="Confirmed">Confirmed</option>
                  <option value="CheckedIn">CheckedIn</option>
                  <option value="Cancelled">Cancelled</option>
                </select>
              </div>
              <div className="form-field">
                <label htmlFor="guest">Guest</label>
                <select id="guest" name="guest" value={form.guest} onChange={onChange} required>
                  <option value="">Select guest</option>
                  {guests.map((g) => {
                    const guest = unwrapResponse(g) || g
                    return (
                      <option key={guest.id} value={guest.id}>
                        {guest.name} ({guest.email})
                      </option>
                    )
                  })}
                </select>
              </div>
              <div className="form-field">
                <label htmlFor="room">Room</label>
                <select id="room" name="room" value={form.room} onChange={onChange} required>
                  <option value="">Select room</option>
                  {rooms.map((r) => {
                    const room = unwrapResponse(r) || r
                    return (
                      <option key={room.id} value={room.id}>
                        Room {room.number} - {room.type}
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
                {editingId ? 'Save changes' : 'Create Booking'}
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Booking List</h2>
        </div>
        <div className="card-body">
          {loading && <div className="empty-state">Loading bookings...</div>}
          {!loading && items.length === 0 && <div className="empty-state">No bookings yet. Create one above.</div>}
          {!loading && items.length > 0 && (
            <div className="table-wrapper">
              <table className="table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Check In</th>
                    <th>Check Out</th>
                    <th>Status</th>
                    <th>Guest ID</th>
                    <th>Room ID</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((raw) => {
                    const item = unwrapResponse(raw) || raw
                    return (
                      <tr key={item.id}>
                        <td>{item.id}</td>
                        <td>{item.check_in}</td>
                        <td>{item.check_out}</td>
                        <td>{item.status}</td>
                        <td>{item.guest_id}</td>
                        <td>{item.room_id}</td>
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

export default BookingList
