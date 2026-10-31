import React, { useEffect, useState } from 'react'
import { api, getList, extractItems, unwrapResponse } from '../api'

const emptyForm = { amount: '', paid_on: '', booking: '' }

function PaymentList() {
  const [items, setItems] = useState([])
  const [bookings, setBookings] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [editingId, setEditingId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [paymentsData, bookingsData] = await Promise.all([
        getList('/payment/'),
        getList('/booking/'),
      ])
      setItems(extractItems(paymentsData, ['payment']))
      setBookings(extractItems(bookingsData, ['booking']))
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
      amount: Number(form.amount),
      paid_on: form.paid_on,
      booking: Number(form.booking),
    }
    try {
      if (editingId) {
        await api.put(`/payment/${editingId}/`, payload)
        setMessage('Payment updated successfully.')
      } else {
        await api.post('/payment/', payload)
        setMessage('Payment created successfully.')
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
      amount: entity.amount ?? '',
      paid_on: entity.paid_on || '',
      booking: entity.booking_id ?? '',
    })
    setMessage('')
    setError('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const onDelete = async (id) => {
    if (!window.confirm('Delete this payment?')) return
    setError('')
    setMessage('')
    try {
      await api.del(`/payment/${id}/`)
      setMessage('Payment deleted successfully.')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1 className="page-title">Payments</h1>
          <p className="page-subtitle">Record and track payments</p>
        </div>
      </header>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">{editingId ? 'Edit Payment' : 'New Payment'}</h2>
        </div>
        <div className="card-body">
          {error && <div className="alert alert-error">{error}</div>}
          {message && <div className="alert alert-success">{message}</div>}
          <form onSubmit={onSubmit}>
            <div className="form-grid">
              <div className="form-field">
                <label htmlFor="amount">Amount</label>
                <input id="amount" name="amount" type="number" step="0.01" value={form.amount} onChange={onChange} required />
              </div>
              <div className="form-field">
                <label htmlFor="paid_on">Paid On</label>
                <input id="paid_on" name="paid_on" type="date" value={form.paid_on} onChange={onChange} required />
              </div>
              <div className="form-field">
                <label htmlFor="booking">Booking</label>
                <select id="booking" name="booking" value={form.booking} onChange={onChange} required>
                  <option value="">Select booking</option>
                  {bookings.map((b) => {
                    const booking = unwrapResponse(b) || b
                    return (
                      <option key={booking.id} value={booking.id}>
                        Booking #{booking.id}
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
                {editingId ? 'Save changes' : 'Create Payment'}
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Payment List</h2>
        </div>
        <div className="card-body">
          {loading && <div className="empty-state">Loading payments...</div>}
          {!loading && items.length === 0 && <div className="empty-state">No payments yet. Create one above.</div>}
          {!loading && items.length > 0 && (
            <div className="table-wrapper">
              <table className="table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Amount</th>
                    <th>Paid On</th>
                    <th>Booking ID</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((raw) => {
                    const item = unwrapResponse(raw) || raw
                    return (
                      <tr key={item.id}>
                        <td>{item.id}</td>
                        <td>${Number(item.amount).toFixed(2)}</td>
                        <td>{item.paid_on}</td>
                        <td>{item.booking_id}</td>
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

export default PaymentList
