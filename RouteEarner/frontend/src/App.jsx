import { useEffect, useState } from 'react'
import './App.css'

function App() {
  const [apiStatus, setApiStatus] = useState('Checking...')
  const [drivers, setDrivers] = useState([])
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    async function loadDashboard() {
      try {
        const [healthResponse, driversResponse, requestsResponse] =
          await Promise.all([
            fetch('http://127.0.0.1:8000/health'),
            fetch('http://127.0.0.1:8000/drivers/'),
            fetch('http://127.0.0.1:8000/requests/'),
          ])

        if (
          !healthResponse.ok ||
          !driversResponse.ok ||
          !requestsResponse.ok
        ) {
          throw new Error('Could not retrieve dashboard information.')
        }

        const [healthData, driversData, requestsData] =
          await Promise.all([
            healthResponse.json(),
            driversResponse.json(),
            requestsResponse.json(),
          ])

        setApiStatus(healthData.status)
        setDrivers(driversData)
        setRequests(requestsData)

      } catch (err) {
        setApiStatus('Disconnected')
        setError(err.message)

      } finally {
        setLoading(false)
      }
    }

    loadDashboard()
  }, [])

  const completedDeliveries = requests.filter(
    (request) =>
      ['delivered', 'completed'].includes(
        request.status.toLowerCase()
      )
  ).length

  const totalRequestValue = requests.reduce(
    (total, request) => total + Number(request.fare || 0),
    0
  )

  const formatNaira = (amount) =>
    new Intl.NumberFormat('en-NG', {
      style: 'currency',
      currency: 'NGN',
      maximumFractionDigits: 0,
    }).format(amount)

  const statistics = [
    {
      title: 'Total Drivers',
      value: drivers.length,
      description: 'Registered drivers',
      icon: '🚗',
    },
    {
      title: 'Total Requests',
      value: requests.length,
      description: 'All ride and delivery requests',
      icon: '📋',
    },
    {
      title: 'Completed Deliveries',
      value: completedDeliveries,
      description: 'Successfully completed',
      icon: '📦',
    },
    {
      title: 'Total Request Value',
      value: formatNaira(totalRequestValue),
      description: 'Sum of submitted fares',
      icon: '💰',
    },
  ]

  const recentRequests = [...requests].reverse().slice(0, 5)

  return (
    <div className="dashboard">

      <aside className="sidebar">
        <div className="brand">
  <div className="brand-header">
    <img
      src="/images/routeearner-logo-transparent.png"
      alt="RouteEarner logo"
    />
    <h2>RouteEarner</h2>
  </div>
  <p>Management Portal</p>
</div>

        <nav>
          <a href="#" className="active">Dashboard</a>
          <a href="#">Drivers</a>
          <a href="#">Ride Requests</a>
          <a href="#">Deliveries</a>
          <a href="#">Transactions</a>
          <a href="#">Reports</a>
          <a href="#">Settings</a>
        </nav>

        <div className="sidebar-footer">
          <p>RouteEarner Platform</p>
          <small>Version 1.0.0</small>
        </div>
      </aside>

      <main className="main-content">

        <header className="topbar">
          <div>
            <h1>Dashboard</h1>
            <p>Welcome to your RouteEarner management dashboard.</p>
          </div>

          <div className="admin-profile">
            <div className="avatar">A</div>
            <div>
              <strong>Administrator</strong>
              <small>Platform Admin</small>
            </div>
          </div>
        </header>

        <section className="api-connection">
          <strong>Backend API:</strong>{' '}
          <span>{apiStatus}</span>
        </section>

        {error && (
          <p className="error-message">
            {error}
          </p>
        )}

        <section className="statistics-grid">
          {statistics.map((item) => (
            <div className="stat-card" key={item.title}>
              <div className="stat-icon">{item.icon}</div>
              <h3>{item.title}</h3>
              <h2>
                {loading ? 'Loading...' : item.value}
              </h2>
              <p>{item.description}</p>
            </div>
          ))}
        </section>

        <section className="requests-section">
          <div className="section-heading">
            <div>
              <h2>Recent Requests</h2>
              <p>Overview of recent customer requests.</p>
            </div>

            <button type="button">View All</button>
          </div>

          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Request ID</th>
                  <th>Customer</th>
                  <th>Destination</th>
                  <th>Type</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan="5">Loading requests...</td>
                  </tr>
                ) : recentRequests.length === 0 ? (
                  <tr>
                    <td colSpan="5">No customer requests found.</td>
                  </tr>
                ) : (
                  recentRequests.map((request) => (
                    <tr key={request.id}>
                      <td>
                        REQ{String(request.id).padStart(3, '0')}
                      </td>

                      <td>{request.customer_name}</td>

                      <td>{request.destination}</td>

                      <td>
                        {request.request_type.charAt(0).toUpperCase() +
                          request.request_type.slice(1)}
                      </td>

                      <td>
                        <span
                          className={`status ${request.status.toLowerCase()}`}
                        >
                          {request.status}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
                <section className="requests-section">
          <div className="section-heading">
            <div>
              <h2>Registered Drivers</h2>
              <p>Drivers registered on the RouteEarner platform.</p>
            </div>
          </div>

          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Driver ID</th>
                  <th>Name</th>
                  <th>Phone</th>
                  <th>Vehicle</th>
                  <th>Deliveries</th>
                  <th>Wallet Balance</th>
                </tr>
              </thead>

              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan="6">Loading drivers...</td>
                  </tr>
                ) : drivers.length === 0 ? (
                  <tr>
                    <td colSpan="6">No registered drivers found.</td>
                  </tr>
                ) : (
                  drivers.map((driver) => (
                    <tr key={driver.id}>
                      <td>{driver.id}</td>
                      <td>{driver.name}</td>
                      <td>{driver.phone}</td>
                      <td>{driver.vehicle}</td>
                      <td>{driver.deliveries}</td>
                      <td>{formatNaira(driver.wallet_balance)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

      </main>
    </div>
  )
}

export default App