import { useEffect, useState } from "react";
import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

function formatNaira(kobo) {
  return new Intl.NumberFormat("en-NG", {
    style: "currency",
    currency: "NGN",
    maximumFractionDigits: 2,
  }).format((Number(kobo) || 0) / 100);
}

async function apiRequest(path, token, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || data);
    throw new Error(message || `Request failed (${response.status})`);
  }

  return data;
}

export default function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem("paysplit_token") || ""
  );
  const [user, setUser] = useState(null);
  const [page, setPage] = useState("Dashboard");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const [wallets, setWallets] = useState([]);
  const [beneficiaries, setBeneficiaries] = useState([]);
  const [rules, setRules] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [preview, setPreview] = useState(null);

  const [loginForm, setLoginForm] = useState({
    email: "",
    password: "",
  });

  const [walletForm, setWalletForm] = useState({
    name: "",
    category: "Savings",
    target_amount: "",
    description: "",
  });

  const [beneficiaryForm, setBeneficiaryForm] = useState({
    name: "",
    category: "Family Support",
    bank_name: "",
    bank_code: "",
    account_number: "",
    narration: "",
  });

  const [ruleForm, setRuleForm] = useState({
    name: "",
    destination_type: "wallet",
    destination_id: "",
    allocation_type: "percentage",
    value: "",
    priority: 5,
  });

  const [salaryAmount, setSalaryAmount] = useState("600000");

  useEffect(() => {
    if (token) {
      loadAccount();
    }
    // Load the account whenever the saved login token changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  async function loadAccount() {
    setLoading(true);
    setError("");

    try {
      const account = await apiRequest("/auth/me", token);
      setUser(account);

      const [
        walletData,
        beneficiaryData,
        ruleData,
        transactionData,
        notificationData,
      ] = await Promise.all([
        apiRequest("/wallets/", token),
        apiRequest("/beneficiaries/", token),
        apiRequest("/split-rules/", token),
        apiRequest("/transactions/", token),
        apiRequest("/notifications/", token),
      ]);

      setWallets(walletData);
      setBeneficiaries(beneficiaryData);
      setRules(ruleData);
      setTransactions(transactionData);
      setNotifications(notificationData);
    } catch (err) {
      setError(err.message);
      if (
        err.message.toLowerCase().includes("token") ||
        err.message.toLowerCase().includes("credentials")
      ) {
        logout();
      }
    } finally {
      setLoading(false);
    }
  }

  async function login(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");

    try {
      const result = await apiRequest("/auth/login", null, {
        method: "POST",
        body: JSON.stringify(loginForm),
      });

      localStorage.setItem("paysplit_token", result.access_token);
      setToken(result.access_token);
      setMessage("Login successful.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    localStorage.removeItem("paysplit_token");
    setToken("");
    setUser(null);
    setWallets([]);
    setBeneficiaries([]);
    setRules([]);
    setPreview(null);
    setPage("Dashboard");
  }

  async function createWallet(event) {
    event.preventDefault();
    setError("");
    setMessage("");

    try {
      const payload = {
        name: walletForm.name,
        category: walletForm.category,
        target_amount_kobo: walletForm.target_amount
          ? Math.round(Number(walletForm.target_amount) * 100)
          : null,
        description: walletForm.description || null,
      };

      await apiRequest("/wallets/", token, {
        method: "POST",
        body: JSON.stringify(payload),
      });

      setWalletForm({
        name: "",
        category: "Savings",
        target_amount: "",
        description: "",
      });

      setMessage("Wallet created successfully.");
      await loadAccount();
    } catch (err) {
      setError(err.message);
    }
  }

  async function createBeneficiary(event) {
    event.preventDefault();
    setError("");
    setMessage("");

    try {
      await apiRequest("/beneficiaries/", token, {
        method: "POST",
        body: JSON.stringify(beneficiaryForm),
      });

      setBeneficiaryForm({
        name: "",
        category: "Family Support",
        bank_name: "",
        bank_code: "",
        account_number: "",
        narration: "",
      });

      setMessage("Beneficiary added successfully.");
      await loadAccount();
    } catch (err) {
      setError(err.message);
    }
  }

  async function createRule(event) {
    event.preventDefault();
    setError("");
    setMessage("");

    try {
      const payload = {
        name: ruleForm.name,
        wallet_id:
          ruleForm.destination_type === "wallet"
            ? Number(ruleForm.destination_id)
            : null,
        beneficiary_id:
          ruleForm.destination_type === "beneficiary"
            ? Number(ruleForm.destination_id)
            : null,
        allocation_type: ruleForm.allocation_type,
        value:
  ruleForm.allocation_type === "fixed"
    ? Math.round(Number(ruleForm.value) * 100)
    : Number(ruleForm.value),
        priority: Number(ruleForm.priority),
      };

      await apiRequest("/split-rules/", token, {
        method: "POST",
        body: JSON.stringify(payload),
      });

      setRuleForm({
        name: "",
        destination_type: "wallet",
        destination_id: "",
        allocation_type: "percentage",
        value: "",
        priority: 5,
      });

      setMessage("Split rule created as a draft. Activate it when ready.");
      await loadAccount();
    } catch (err) {
      setError(err.message);
    }
  }

  async function changeRuleStatus(ruleId, activate) {
    setError("");
    setMessage("");

    try {
      await apiRequest(
        `/split-rules/${ruleId}/${activate ? "activate" : "deactivate"}`,
        token,
        { method: "PUT" }
      );

      setMessage(activate ? "Rule activated." : "Rule deactivated.");
      await loadAccount();
    } catch (err) {
      setError(err.message);
    }
  }

  async function calculateSplit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    setPreview(null);

    try {
      const amountKobo = Math.round(Number(salaryAmount) * 100);

      const result = await apiRequest("/split-preview/", token, {
        method: "POST",
        body: JSON.stringify({ salary_amount_kobo: amountKobo }),
      });

      setPreview(result);
    } catch (err) {
      setError(err.message);
    }
  }

  if (!token) {
    return (
      <div className="login-screen">
        <div className="login-card">
          <div className="brand-mark">P</div>
          <h1>PaySplit</h1>
          <p className="muted">Your salary. Your rules. Your future.</p>

          <h2>Welcome back</h2>
          <p className="muted">Sign in to manage your salary allocations.</p>

          {error && <div className="alert error">{error}</div>}
          {message && <div className="alert success">{message}</div>}

          <form onSubmit={login}>
            <label>Email address</label>
            <input
              type="email"
              required
              value={loginForm.email}
              onChange={(e) =>
                setLoginForm({ ...loginForm, email: e.target.value })
              }
              placeholder="you@example.com"
            />

            <label>Password</label>
            <input
              type="password"
              required
              value={loginForm.password}
              onChange={(e) =>
                setLoginForm({ ...loginForm, password: e.target.value })
              }
              placeholder="Enter your password"
            />

            <button className="primary-button full-width" disabled={loading}>
              {loading ? "Signing in..." : "Sign in"}
            </button>
          </form>

          <p className="login-note">
            PaySplit demonstration environment
          </p>
        </div>
      </div>
    );
  }

  if (loading && !user) {
    return <div className="loading-screen">Loading your PaySplit account...</div>;
  }

  if (!user) {
    return (
      <div className="loading-screen">
        <p>Unable to load your account.</p>
        {error && <div className="alert error">{error}</div>}
        <button className="secondary-button" onClick={logout}>
          Return to login
        </button>
      </div>
    );
  }

  const kycApproved = user.kyc_status === "approved";

  const navigation = [
  "Dashboard",
  "Wallets",
  "Beneficiaries",
  "Split Rules",
  "Salary Calculator",
  "Transactions",
  "Notifications",
];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-mark small">P</div>
          <span>PaySplit</span>
        </div>

        <div className="sidebar-label">MENU</div>

        <nav>
          {navigation.map((item) => (
            <button
              key={item}
              className={`nav-item ${page === item ? "selected" : ""}`}
              onClick={() => {
                setPage(item);
                setMessage("");
                setError("");
              }}
            >
              <span className="nav-dot" />
{item}

{item === "Notifications" &&
  notifications.filter((notification) => !notification.is_read).length > 0 && (
    <span className="notification-badge">
      {notifications.filter((notification) => !notification.is_read).length}
    </span>
  )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-help">
            <span className="help-icon">?</span>
            <div>
              <strong>Need help?</strong>
              <small>PaySplit support</small>
            </div>
          </div>
          <button className="logout-button" onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="topbar-label">PAYMENT MANAGEMENT</span>
            <h2>{page}</h2>
          </div>

          <div className="user-profile">
            <div className="avatar">
              {user.first_name?.charAt(0)}
              {user.last_name?.charAt(0)}
            </div>
            <div>
              <strong>
                {user.first_name} {user.last_name}
              </strong>
              <small>{user.email}</small>
            </div>
          </div>
        </header>

        <div className="content-area">
          {error && <div className="alert error">{error}</div>}
          {message && <div className="alert success">{message}</div>}

          {!kycApproved && (
            <div className="alert warning">
              Your KYC status is <strong>{user.kyc_status}</strong>. Wallet,
              beneficiary and split-rule financial actions require KYC
              approval. This demonstration account may need admin review.
            </div>
          )}

          {page === "Dashboard" && (
            <>
              <section className="welcome-section">
                <div>
                  <span className="eyebrow">YOUR FINANCIAL CONTROL CENTRE</span>
                  <h1>Hello, {user.first_name}.</h1>
                  <p>
                    Organise your salary and put your money to work according
                    to your own rules.
                  </p>
                </div>
                <div className="welcome-icon">₦</div>
              </section>

              <section className="summary-grid">
                <div className="summary-card">
                  <span className="summary-icon">▣</span>
                  <p>Total wallets</p>
                  <h2>{wallets.length}</h2>
                  <small>Your savings destinations</small>
                </div>

                <div className="summary-card">
                  <span className="summary-icon">⇢</span>
                  <p>Beneficiaries</p>
                  <h2>{beneficiaries.length}</h2>
                  <small>Your payment destinations</small>
                </div>

                <div className="summary-card">
                  <span className="summary-icon">⚙</span>
                  <p>Split rules</p>
                  <h2>{rules.length}</h2>
                  <small>
                    {rules.filter((rule) => rule.is_active).length} active
                  </small>
                </div>

                <div className="summary-card status-card">
                  <span className="summary-icon">✓</span>
                  <p>Account verification</p>
                  <h2 className="status-text">
                    {kycApproved ? "Approved" : "Pending"}
                  </h2>
                  <small>
                    Email {user.is_email_verified ? "verified" : "unverified"}
                  </small>
                </div>
              </section>

              <section className="dashboard-grid">
                <div className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Your wallets</h3>
                      <p>Where your salary savings can go.</p>
                    </div>
                    <button
                      className="text-button"
                      onClick={() => setPage("Wallets")}
                    >
                      View all
                    </button>
                  </div>

                  {wallets.length === 0 ? (
                    <p className="empty-state">You have not created a wallet yet.</p>
                  ) : (
                    wallets.slice(0, 4).map((wallet) => (
                      <div className="list-row" key={wallet.id}>
                        <div className="item-icon wallet-icon">₦</div>
                        <div className="row-main">
                          <strong>{wallet.name}</strong>
                          <small>{wallet.category}</small>
                        </div>
                        <span className="row-value">
                          {wallet.target_amount_kobo
                            ? formatNaira(wallet.target_amount_kobo)
                            : "No target"}
                        </span>
                      </div>
                    ))
                  )}
                </div>

                <div className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Split rules</h3>
                      <p>How your salary will be allocated.</p>
                    </div>
                    <button
                      className="text-button"
                      onClick={() => setPage("Split Rules")}
                    >
                      Manage
                    </button>
                  </div>

                  {rules.length === 0 ? (
                    <p className="empty-state">No split rules created yet.</p>
                  ) : (
                    rules.slice(0, 4).map((rule) => (
                      <div className="list-row" key={rule.id}>
                        <div className="item-icon rule-icon">%</div>
                        <div className="row-main">
                          <strong>{rule.name}</strong>
                          <small>
                            Priority {rule.priority} · {rule.allocation_type}
                          </small>
                        </div>
                        <span
                          className={`status-pill ${
                            rule.is_active ? "active" : "inactive"
                          }`}
                        >
                          {rule.is_active ? "Active" : "Draft"}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </section>

              <div className="demo-notice">
                <strong>Important:</strong> This dashboard currently displays
                account setup information. It does not represent a live bank
                balance or confirm that any money has moved.
              </div>
            </>
          )}

          {page === "Wallets" && (
            <section className="page-grid">
              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Create a wallet</h3>
                    <p>Set up a destination for your savings.</p>
                  </div>
                </div>

                <form onSubmit={createWallet} className="form-stack">
                  <label>Wallet name</label>
                  <input
                    required
                    minLength="2"
                    value={walletForm.name}
                    onChange={(e) =>
                      setWalletForm({ ...walletForm, name: e.target.value })
                    }
                    placeholder="e.g. Emergency Savings"
                  />

                  <label>Category</label>
                  <select
                    value={walletForm.category}
                    onChange={(e) =>
                      setWalletForm({ ...walletForm, category: e.target.value })
                    }
                  >
                    <option>Savings</option>
                    <option>Emergency Fund</option>
                    <option>Education</option>
                    <option>Housing</option>
                    <option>Travel</option>
                    <option>Other</option>
                  </select>

                  <label>Target amount (₦) — optional</label>
                  <input
                    type="number"
                    min="1"
                    value={walletForm.target_amount}
                    onChange={(e) =>
                      setWalletForm({
                        ...walletForm,
                        target_amount: e.target.value,
                      })
                    }
                    placeholder="500000"
                  />

                  <label>Description — optional</label>
                  <textarea
                    value={walletForm.description}
                    onChange={(e) =>
                      setWalletForm({
                        ...walletForm,
                        description: e.target.value,
                      })
                    }
                    placeholder="What are you saving for?"
                  />

                  <button className="primary-button" disabled={!kycApproved}>
                    Create wallet
                  </button>
                </form>
              </div>

              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Your wallets</h3>
                    <p>{wallets.length} wallet(s) created</p>
                  </div>
                </div>

                {wallets.length === 0 ? (
                  <p className="empty-state">Your wallets will appear here.</p>
                ) : (
                  wallets.map((wallet) => (
                    <div className="wallet-card" key={wallet.id}>
                      <div className="item-icon wallet-icon">₦</div>
                      <div>
                        <strong>{wallet.name}</strong>
                        <p>{wallet.category}</p>
                        {wallet.description && <small>{wallet.description}</small>}
                        <div className="wallet-target">
                          Target:{" "}
                          {wallet.target_amount_kobo
                            ? formatNaira(wallet.target_amount_kobo)
                            : "Not set"}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </section>
          )}

          {page === "Beneficiaries" && (
            <section className="page-grid">
              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Add beneficiary</h3>
                    <p>Save a person or account for future allocations.</p>
                  </div>
                </div>

                <form onSubmit={createBeneficiary} className="form-stack">
                  <label>Beneficiary name</label>
                  <input
                    required
                    value={beneficiaryForm.name}
                    onChange={(e) =>
                      setBeneficiaryForm({
                        ...beneficiaryForm,
                        name: e.target.value,
                      })
                    }
                    placeholder="Full name"
                  />

                  <label>Category</label>
                  <input
                    required
                    value={beneficiaryForm.category}
                    onChange={(e) =>
                      setBeneficiaryForm({
                        ...beneficiaryForm,
                        category: e.target.value,
                      })
                    }
                    placeholder="e.g. Family Support"
                  />

                  <label>Bank name</label>
                  <input
                    required
                    value={beneficiaryForm.bank_name}
                    onChange={(e) =>
                      setBeneficiaryForm({
                        ...beneficiaryForm,
                        bank_name: e.target.value,
                      })
                    }
                    placeholder="Bank name"
                  />

                  <label>Bank code — optional</label>
                  <input
                    value={beneficiaryForm.bank_code}
                    onChange={(e) =>
                      setBeneficiaryForm({
                        ...beneficiaryForm,
                        bank_code: e.target.value,
                      })
                    }
                    placeholder="Bank code"
                  />

                  <label>Account number</label>
                  <input
                    required
                    minLength="10"
                    maxLength="30"
                    value={beneficiaryForm.account_number}
                    onChange={(e) =>
                      setBeneficiaryForm({
                        ...beneficiaryForm,
                        account_number: e.target.value,
                      })
                    }
                    placeholder="Enter account number"
                  />

                  <label>Narration — optional</label>
                  <input
                    value={beneficiaryForm.narration}
                    onChange={(e) =>
                      setBeneficiaryForm({
                        ...beneficiaryForm,
                        narration: e.target.value,
                      })
                    }
                    placeholder="Payment description"
                  />

                  <button className="primary-button" disabled={!kycApproved}>
                    Add beneficiary
                  </button>
                </form>
              </div>

              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Saved beneficiaries</h3>
                    <p>{beneficiaries.length} beneficiary(s)</p>
                  </div>
                </div>

                {beneficiaries.length === 0 ? (
                  <p className="empty-state">
                    Your beneficiaries will appear here.
                  </p>
                ) : (
                  beneficiaries.map((beneficiary) => (
                    <div className="list-row" key={beneficiary.id}>
                      <div className="item-icon beneficiary-icon">↗</div>
                      <div className="row-main">
                        <strong>{beneficiary.name}</strong>
                        <small>
                          {beneficiary.bank_name} ·{" "}
                          {beneficiary.masked_account_number}
                        </small>
                        <small>{beneficiary.category}</small>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </section>
          )}

          {page === "Split Rules" && (
            <section className="page-grid">
              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Create a split rule</h3>
                    <p>Define how part of your salary should be allocated.</p>
                  </div>
                </div>

                <form onSubmit={createRule} className="form-stack">
                  <label>Rule name</label>
                  <input
                    required
                    value={ruleForm.name}
                    onChange={(e) =>
                      setRuleForm({ ...ruleForm, name: e.target.value })
                    }
                    placeholder="e.g. Monthly Savings"
                  />

                  <label>Destination type</label>
                  <select
                    value={ruleForm.destination_type}
                    onChange={(e) =>
                      setRuleForm({
                        ...ruleForm,
                        destination_type: e.target.value,
                        destination_id: "",
                      })
                    }
                  >
                    <option value="wallet">Wallet</option>
                    <option value="beneficiary">Beneficiary</option>
                  </select>

                  <label>Destination</label>
                  <select
                    required
                    value={ruleForm.destination_id}
                    onChange={(e) =>
                      setRuleForm({
                        ...ruleForm,
                        destination_id: e.target.value,
                      })
                    }
                  >
                    <option value="">Select destination</option>
                    {ruleForm.destination_type === "wallet"
                      ? wallets.map((wallet) => (
                          <option key={wallet.id} value={wallet.id}>
                            {wallet.name}
                          </option>
                        ))
                      : beneficiaries.map((beneficiary) => (
                          <option key={beneficiary.id} value={beneficiary.id}>
                            {beneficiary.name}
                          </option>
                        ))}
                  </select>

                  <label>Allocation type</label>
                  <select
                    value={ruleForm.allocation_type}
                    onChange={(e) =>
                      setRuleForm({
                        ...ruleForm,
                        allocation_type: e.target.value,
                        value: "",
                      })
                    }
                  >
                    <option value="percentage">Percentage (%)</option>
                    <option value="fixed">Fixed amount (₦)</option>
                  </select>

                  <label>
                    {ruleForm.allocation_type === "percentage"
                      ? "Percentage"
                      : "Fixed amount (₦)"}
                  </label>
                  <input
                    type="number"
                    required
                    min="1"
                    max={
                      ruleForm.allocation_type === "percentage"
                        ? "100"
                        : undefined
                    }
                    value={ruleForm.value}
                    onChange={(e) =>
                      setRuleForm({ ...ruleForm, value: e.target.value })
                    }
                    placeholder={
                      ruleForm.allocation_type === "percentage"
                        ? "20"
                        : "50000"
                    }
                  />

                  <label>Priority (1 is highest)</label>
                  <select
                    value={ruleForm.priority}
                    onChange={(e) =>
                      setRuleForm({
                        ...ruleForm,
                        priority: Number(e.target.value),
                      })
                    }
                  >
                    {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((number) => (
                      <option key={number} value={number}>
                        {number}
                      </option>
                    ))}
                  </select>

                  <button
                    className="primary-button"
                    disabled={!kycApproved || !ruleForm.destination_id}
                  >
                    Save draft rule
                  </button>
                </form>
              </div>

              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Your split rules</h3>
                    <p>Activate a draft when you are ready.</p>
                  </div>
                </div>

                {rules.length === 0 ? (
                  <p className="empty-state">No split rules created yet.</p>
                ) : (
                  rules.map((rule) => (
                    <div className="rule-card" key={rule.id}>
                      <div className="rule-card-top">
                        <div>
                          <strong>{rule.name}</strong>
                          <p>
                            Priority {rule.priority} ·{" "}
                            {rule.allocation_type === "percentage"
                              ? `${rule.value}%`
                              : formatNaira(rule.value * 100)}
                          </p>
                        </div>
                        <span
                          className={`status-pill ${
                            rule.is_active ? "active" : "inactive"
                          }`}
                        >
                          {rule.is_active ? "Active" : "Draft"}
                        </span>
                      </div>

                      <small>
                        {rule.wallet_id
                          ? `Wallet ID: ${rule.wallet_id}`
                          : `Beneficiary ID: ${rule.beneficiary_id}`}
                      </small>

                      <button
                        className={
                          rule.is_active
                            ? "secondary-button"
                            : "primary-button"
                        }
                        onClick={() =>
                          changeRuleStatus(rule.id, !rule.is_active)
                        }
                        disabled={!kycApproved}
                      >
                        {rule.is_active ? "Deactivate rule" : "Activate rule"}
                      </button>
                    </div>
                  ))
                )}
              </div>
            </section>
          )}

          {page === "Salary Calculator" && (
            <section className="calculator-layout">
              <div className="panel calculator-panel">
                <span className="eyebrow">PLAN YOUR ALLOCATIONS</span>
                <h3>Salary split preview</h3>
                <p>
                  Enter a salary amount to see how your currently active rules
                  would allocate it.
                </p>

                <form onSubmit={calculateSplit} className="form-stack">
                  <label>Salary amount (₦)</label>
                  <input
                    type="number"
                    required
                    min="1"
                    value={salaryAmount}
                    onChange={(e) => setSalaryAmount(e.target.value)}
                  />
                  <button className="primary-button" disabled={!kycApproved}>
                    Calculate allocation
                  </button>
                </form>
              </div>

              <div className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Allocation results</h3>
                    <p>Your calculation will appear here.</p>
                  </div>
                </div>

                {!preview ? (
                  <p className="empty-state">
                    Enter your salary and select Calculate allocation.
                  </p>
                ) : (
                  <>
                    <div className="calculation-total">
                      <small>Salary amount</small>
                      <h2>{formatNaira(preview.salary_amount_kobo)}</h2>
                    </div>

                    <div className="calculation-row">
                      <span>Total allocated</span>
                      <strong>
                        {formatNaira(preview.allocated_amount_kobo)}
                      </strong>
                    </div>

                    <div className="calculation-row">
                      <span>Remaining salary</span>
                      <strong>
                        {formatNaira(preview.remaining_amount_kobo)}
                      </strong>
                    </div>

                    <h4 className="allocation-heading">Allocation breakdown</h4>

                    {preview.allocations.map((allocation, index) => (
                      <div className="list-row" key={`${allocation.rule_id}-${index}`}>
                        <div className="item-icon rule-icon">₦</div>
                        <div className="row-main">
                          <strong>{allocation.rule_name}</strong>
                          <small>Priority {allocation.priority}</small>
                        </div>
                        <strong>{formatNaira(allocation.amount_kobo)}</strong>
                      </div>
                    ))}
                  </>
                )}

                <div className="demo-notice">
                  This is a calculation preview only. It does not initiate a
                  bank transfer or move money.
                </div>
              </div>
            </section>
          )}
          {page === "Transactions" && (
  <section className="panel">
    <div className="panel-heading">
      <div>
        <span className="eyebrow">ACCOUNT ACTIVITY</span>
        <h3>Transaction History</h3>
        <p>View allocations recorded from your salary payments.</p>
      </div>
    </div>

    {transactions.length === 0 ? (
      <p className="empty-state">
        No transactions have been recorded yet.
      </p>
    ) : (
      <div className="transaction-list">
        {transactions.map((transaction) => (
          <div className="list-row" key={transaction.id}>
            <div className="item-icon rule-icon">₦</div>

            <div className="row-main">
              <strong>{transaction.description || "Salary allocation"}</strong>

              <small>
                {transaction.destination_type === "wallet"
                  ? "Savings wallet"
                  : "Beneficiary transfer"}
              </small>

              <small>Reference: {transaction.reference}</small>

              <small>
                {new Date(transaction.created_at).toLocaleString("en-NG")}
              </small>
            </div>

            <div>
              <strong>{formatNaira(transaction.amount_kobo)}</strong>
              <small className="transaction-status">
                {transaction.status}
              </small>
            </div>
          </div>
        ))}
      </div>
    )}

    <div className="demo-notice">
      Pending transactions represent recorded allocation instructions.
      They do not confirm that money has been transferred to a bank account.
    </div>
  </section>
)}
{page === "Notifications" && (
  <section className="panel">
    <div className="panel-heading">
      <div>
        <span className="eyebrow">ACCOUNT UPDATES</span>
        <h3>Notifications</h3>
        <p>Stay informed about your salary payments and allocations.</p>
      </div>

      <button
        className="secondary-button"
        onClick={async () => {
          try {
            await apiRequest("/notifications/read-all", token, {
              method: "PUT",
            });

            setNotifications((current) =>
              current.map((notification) => ({
                ...notification,
                is_read: true,
              }))
            );
          } catch (err) {
            setError(err.message);
          }
        }}
      >
        Mark all as read
      </button>
    </div>

    {notifications.length === 0 ? (
      <p className="empty-state">
        You have no notifications yet.
      </p>
    ) : (
      <div className="transaction-list">
        {notifications.map((notification) => (
          <div className="list-row" key={notification.id}>
            <div className="item-icon rule-icon">🔔</div>

            <div className="row-main">
              <strong>{notification.title}</strong>
              <small>{notification.message}</small>
              <small>
                {new Date(notification.created_at).toLocaleString("en-NG")}
              </small>
              <small>
                {notification.is_read ? "Read" : "Unread"}
              </small>
            </div>

            {!notification.is_read && (
              <button
                className="secondary-button"
                onClick={async () => {
                  try {
                    await apiRequest(
                      `/notifications/${notification.id}/read`,
                      token,
                      { method: "PUT" }
                    );

                    setNotifications((current) =>
                      current.map((item) =>
                        item.id === notification.id
                          ? { ...item, is_read: true }
                          : item
                      )
                    );
                  } catch (err) {
                    setError(err.message);
                  }
                }}
              >
                Mark as read
              </button>
            )}
          </div>
        ))}
      </div>
    )}
  </section>
)}

          <footer className="footer">
            <span>© 2026 PaySplit</span>
            <span>Designed for smarter salary management</span>
          </footer>
        </div>
      </main>

      <div className="family-photo-card">
        <img src="/family-photo.jpeg" alt="Family photograph" />
      </div>
    </div>
  );
}