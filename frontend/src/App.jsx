import React from 'react'
import { Routes, Route, NavLink } from 'react-router-dom'
import Home from './pages/Home.jsx'
import HotelList from './pages/HotelList.jsx'
import RoomList from './pages/RoomList.jsx'
import GuestList from './pages/GuestList.jsx'
import BookingList from './pages/BookingList.jsx'
import PaymentList from './pages/PaymentList.jsx'
import ReviewList from './pages/ReviewList.jsx'
import AmenityList from './pages/AmenityList.jsx'

const navItems = [
  { to: '/', label: 'Home' },
  { to: '/hotels', label: 'Hotels' },
  { to: '/rooms', label: 'Rooms' },
  { to: '/guests', label: 'Guests' },
  { to: '/bookings', label: 'Bookings' },
  { to: '/payments', label: 'Payments' },
  { to: '/reviews', label: 'Reviews' },
  { to: '/amenities', label: 'Amenities' },
]

function App() {
  return (
    <div className="app">
      <header className="app-header">
        <div className="nav-container">
          <NavLink to="/" className="brand">
            Grand Hotel Bookings
          </NavLink>
          <nav className="nav-links">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main className="app-main">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/hotels" element={<HotelList />} />
          <Route path="/rooms" element={<RoomList />} />
          <Route path="/guests" element={<GuestList />} />
          <Route path="/bookings" element={<BookingList />} />
          <Route path="/payments" element={<PaymentList />} />
          <Route path="/reviews" element={<ReviewList />} />
          <Route path="/amenities" element={<AmenityList />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
