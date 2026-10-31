import React from 'react'
import { Link } from 'react-router-dom'

const entities = [
  { to: '/hotels', title: 'Hotels', description: 'Manage hotel properties and locations' },
  { to: '/rooms', title: 'Rooms', description: 'Track rooms, types and nightly rates' },
  { to: '/guests', title: 'Guests', description: 'Keep guest profiles and contact details' },
  { to: '/bookings', title: 'Bookings', description: 'Create and manage reservations' },
  { to: '/payments', title: 'Payments', description: 'Record payments for bookings' },
  { to: '/reviews', title: 'Reviews', description: 'Collect guest feedback and ratings' },
  { to: '/amenities', title: 'Amenities', description: 'Manage hotel amenities and pricing' },
]

function Home() {
  return (
    <section className="home-hero">
      <div className="card hero-card">
        <div>
          <h1 className="hero-title">Welcome to Grand Hotel Bookings</h1>
          <p className="hero-text">
            A complete hotel booking management experience. Navigate using the menu above to manage
            hotels, rooms, guests, bookings, payments, reviews and amenities with full create, edit
            and delete support.
          </p>
        </div>
        <div className="actions">
          <Link className="btn btn-primary" to="/bookings">
            Manage Bookings
          </Link>
          <Link className="btn btn-ghost" to="/rooms">
            View Rooms
          </Link>
        </div>
      </div>
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Quick access</h2>
            <p className="page-subtitle">Jump straight to any entity</p>
          </div>
        </div>
        <div className="card-body">
          <div className="entity-grid">
            {entities.map((entity) => (
              <Link key={entity.to} to={entity.to} className="entity-card">
                <span className="entity-card-title">{entity.title}</span>
                <span className="entity-card-subtitle">{entity.description}</span>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}

export default Home
