import React, { useEffect, useState } from "react";
import {
  LayoutDashboard,
  Database,
  Upload,
  LogOut,
  FileSpreadsheet,
  Trash2,
  Eye,
  BarChart3,
  RefreshCw,
  Sparkles,
  Bot,
  Lightbulb,
  LineChart,
  FileDown,
} from "lucide-react";

import api from "./api";
import VisualizationPanel from "./components/VisualizationPanel";
import AnalyticsPanel from "./components/AnalyticsPanel";
import AIAssistant from "./components/AIAssistant";
import InsightsPanel from "./components/InsightsPanel";
import ReportExportButton from "./components/ReportExportButton";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("bic_token"));
  const [user, setUser] = useState(null);

  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");

  const [datasets, setDatasets] = useState([]);
  const [overview, setOverview] = useState({});
  const [selected, setSelected] = useState(null);
  const [preview, setPreview] = useState(null);
  const [statistics, setStatistics] = useState(null);

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [activeTab, setActiveTab] = useState("dashboard");

  // Pagination and search
  const [previewPage, setPreviewPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [searchQuery, setSearchQuery] = useState("");
  const [totalPreviewRows, setTotalPreviewRows] = useState(0);
  const [totalFilteredRows, setTotalFilteredRows] = useState(0);
  const [totalPreviewPages, setTotalPreviewPages] = useState(1);

  useEffect(() => {
    if (token) loadDashboard();
  }, [token]);

  // Authentication
  async function authenticate(e) {
    e.preventDefault();
    setLoading(true);
    setMessage("");

    try {
      if (mode === "register") {
        await api.post("/auth/register", {
          full_name: fullName,
          email,
          password,
        });
      }

      const form = new URLSearchParams();
      form.append("username", email);
      form.append("password", password);

      const response = await api.post("/auth/login", form, {
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
      });

      localStorage.setItem("bic_token", response.data.access_token);
      setToken(response.data.access_token);
    } catch (error) {
      setMessage(
        error.response?.data?.detail || "Authentication failed."
      );
    } finally {
      setLoading(false);
    }
  }

  // Load dashboard data
  async function loadDashboard() {
    try {
      const [me, list, stats] = await Promise.all([
        api.get("/auth/me"),
        api.get("/datasets/"),
        api.get("/dashboard/overview"),
      ]);

      setUser(me.data);
      setDatasets(list.data);
      setOverview(stats.data);
    } catch (error) {
      if (error.response?.status === 401) {
        logout();
      } else {
        setMessage("Could not load dashboard data.");
      }
    }
  }

  // Upload dataset
  async function uploadDataset(e) {
    const file = e.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setLoading(true);
    setMessage("");

    try {
      await api.post("/datasets/upload", formData);
      setMessage("Dataset uploaded successfully.");
      await loadDashboard();
    } catch (error) {
      setMessage(
        error.response?.data?.detail || "Upload failed."
      );
    } finally {
      setLoading(false);
      e.target.value = "";
    }
  }

  // Open dataset with pagination
  async function openDataset(
    dataset,
    page = 1,
    size = 20,
    search = ""
  ) {
    setSelected(dataset);

    try {
      const [previewResponse, statsResponse] = await Promise.all([
        api.get(`/datasets/${dataset.id}/preview`, {
          params: {
            page,
            page_size: size,
            search,
          },
        }),

        api.get(`/datasets/${dataset.id}/statistics`),
      ]);

      setPreview(previewResponse.data);
      setStatistics(statsResponse.data);

      setPreviewPage(previewResponse.data.page);
      setPageSize(size);

      setTotalPreviewRows(previewResponse.data.total_rows);
      setTotalFilteredRows(previewResponse.data.filtered_rows);
      setTotalPreviewPages(previewResponse.data.total_pages);

      setSearchQuery(search);
      setActiveTab("dataset");
    } catch (error) {
      setMessage(
        error.response?.data?.detail ||
          "Unable to load dataset details."
      );
    }
  }

  // Change preview page
  function changePreviewPage(page) {
    if (!selected || page < 1 || page > totalPreviewPages) return;

    openDataset(selected, page, pageSize, searchQuery);
  }

  // Change page size
  function changePageSize(size) {
    if (!selected) return;

    openDataset(selected, 1, size, searchQuery);
  }

  // Search dataset
  function searchDataset(e) {
    e.preventDefault();

    if (!selected) return;

    openDataset(selected, 1, pageSize, searchQuery);
  }

  // Clean dataset
  async function cleanDataset(id) {
    setLoading(true);

    try {
      const response = await api.post(`/cleaning/${id}`, {
        missing_strategy: "mean",
        remove_duplicates: true,
      });

      setMessage(
        `Cleaning completed. Removed ${response.data.removed_rows} rows.`
      );

      await loadDashboard();

      // Refresh selected dataset after cleaning
      if (selected) {
        await openDataset(selected);
      }
    } catch (error) {
      setMessage(
        error.response?.data?.detail || "Cleaning failed."
      );
    } finally {
      setLoading(false);
    }
  }

  // Delete dataset
  async function deleteDataset(id) {
    if (!window.confirm("Delete this dataset permanently?")) return;

    try {
      await api.delete(`/datasets/${id}`);

      setMessage("Dataset deleted.");
      setSelected(null);
      setPreview(null);
      setStatistics(null);

      await loadDashboard();
    } catch {
      setMessage("Dataset deletion failed.");
    }
  }

  // Logout
  function logout() {
    localStorage.removeItem("bic_token");

    setToken(null);
    setUser(null);
    setDatasets([]);
    setSelected(null);
    setPreview(null);
    setStatistics(null);
    setActiveTab("dashboard");
  }

  // Login / Register page
  if (!token) {
    return (
      <div className="auth-page">
        <div className="auth-card">
          <div className="brand-icon">
            <BarChart3 size={30} />
          </div>

          <h1>Business Intelligence Copilot</h1>
          <p>Turn your business data into useful insights.</p>

          <form onSubmit={authenticate}>
            {mode === "register" && (
              <input
                placeholder="Full name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            )}

            <input
              type="email"
              placeholder="Email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />

            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              required
            />

            <button disabled={loading}>
              {loading
                ? "Please wait..."
                : mode === "login"
                  ? "Sign In"
                  : "Create Account"}
            </button>
          </form>

          {message && <div className="message">{message}</div>}

          <p className="switch-mode">
            {mode === "login"
              ? "Don't have an account?"
              : "Already have an account?"}

            <button
              className="text-button"
              onClick={() =>
                setMode(mode === "login" ? "register" : "login")
              }
            >
              {mode === "login" ? "Register" : "Login"}
            </button>
          </p>
        </div>
      </div>
    );
  }

  // Main application
  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-brand">
          <BarChart3 size={27} />
          <span>BIC Copilot</span>
        </div>

        <nav>
          <button
            className={activeTab === "dashboard" ? "active" : ""}
            onClick={() => setActiveTab("dashboard")}
          >
            <LayoutDashboard size={19} />
            Dashboard
          </button>

          <button
            className={activeTab === "datasets" ? "active" : ""}
            onClick={() => setActiveTab("datasets")}
          >
            <Database size={19} />
            Datasets
          </button>

          <div className="nav-section-label">WORKSPACE</div>
          <button
            className={activeTab === "dataset" ? "active" : ""}
            onClick={() => setActiveTab("dataset")}
            disabled={!selected}
          >
            <FileSpreadsheet size={19} />
            Dataset Preview
          </button>
          <button
            className={activeTab === "analytics" ? "active" : ""}
            onClick={() => setActiveTab("analytics")}
            disabled={!selected}
          >
            <BarChart3 size={19} />
            Analytics
          </button>
          <button
            className={activeTab === "insights" ? "active" : ""}
            onClick={() => setActiveTab("insights")}
            disabled={!selected}
          >
            <Lightbulb size={19} />
            AI Insights
          </button>
          <button
            className={activeTab === "visualizations" ? "active" : ""}
            onClick={() => setActiveTab("visualizations")}
            disabled={!selected}
          >
            <LineChart size={19} />
            Visualizations
          </button>
          <button
            className={activeTab === "assistant" ? "active" : ""}
            onClick={() => setActiveTab("assistant")}
            disabled={!selected}
          >
            <Bot size={19} />
            AI Assistant
          </button>
          <button
            className={activeTab === "reports" ? "active" : ""}
            onClick={() => setActiveTab("reports")}
            disabled={!selected}
          >
            <FileDown size={19} />
            Reports
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="user-info">
            <div className="avatar">
              {user?.full_name?.charAt(0)?.toUpperCase() || "U"}
            </div>

            <div>
              <strong>{user?.full_name || "User"}</strong>
              <small>{user?.email}</small>
            </div>
          </div>

          <button className="logout" onClick={logout}>
            <LogOut size={18} />
            Logout
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content">
        <header className="topbar">
          <div>
            <h2>
              {{
                dashboard: "Dashboard",
                datasets: "Your Datasets",
                dataset: "Dataset Preview",
                analytics: "Analytics",
                insights: "AI Insights",
                visualizations: "Data Visualizations",
                assistant: "AI Assistant",
                reports: "Reports & Export",
              }[activeTab] || "Business Intelligence"}
            </h2>

            <p>Business Intelligence and Data Analytics Platform</p>
          </div>

          <button className="refresh-btn" onClick={loadDashboard}>
            <RefreshCw size={17} />
            Refresh
          </button>
        </header>

        {/* Notifications */}
        {message && (
          <div className="message">
            {message}
            <button onClick={() => setMessage("")}>×</button>
          </div>
        )}

        {/* Dashboard */}
        {activeTab === "dashboard" && (
          <>
            <section className="welcome-card">
              <div>
                <span className="eyebrow">INTELLIGENCE OVERVIEW</span>

                <h1>Welcome, {user?.full_name || "User"}</h1>

                <p>
                  Manage datasets, analyze business information,
                  and generate insights.
                </p>
              </div>

              <Sparkles size={48} />
            </section>

            <section className="stats-grid">
              <StatCard
                title="Total Datasets"
                value={overview.total_datasets ?? 0}
                icon={<Database />}
              />

              <StatCard
                title="Total Rows"
                value={overview.total_rows ?? 0}
                icon={<FileSpreadsheet />}
              />

              <StatCard
                title="Total Columns"
                value={overview.total_columns ?? 0}
                icon={<BarChart3 />}
              />
            </section>

            <DatasetSection
              datasets={datasets.slice(0, 5)}
              onOpen={openDataset}
              onDelete={deleteDataset}
              uploadDataset={uploadDataset}
            />
          </>
        )}

        {/* All Datasets */}
        {activeTab === "datasets" && (
          <DatasetSection
            datasets={datasets}
            onOpen={openDataset}
            onDelete={deleteDataset}
            uploadDataset={uploadDataset}
          />
        )}

        {/* Dataset Details */}
        {activeTab === "dataset" && selected && (
          <>
            <section className="section-card">
              <div className="section-heading">
                <div>
                  <h3>{selected.filename}</h3>
                  <p>Dataset analysis and preview</p>
                </div>

                <button
                  className="primary-btn"
                  disabled={loading}
                  onClick={() => cleanDataset(selected.id)}
                >
                  <Sparkles size={17} />
                  Clean Dataset
                </button>
              </div>

              {statistics && (
                <div className="stats-grid compact">
                  <StatCard
                    title="Rows"
                    value={statistics.rows}
                  />

                  <StatCard
                    title="Columns"
                    value={statistics.columns}
                  />

                  <StatCard
                    title="Missing Values"
                    value={statistics.missing_values}
                  />

                  <StatCard
                    title="Duplicates"
                    value={statistics.duplicates}
                  />
                </div>
              )}
            </section>


            {/* Data Preview */}
            {preview && (
              <section className="section-card">
                <div className="section-heading">
                  <div>
                    <h3>Data Preview</h3>

                    <p>
                      Showing{" "}
                      {totalFilteredRows.toLocaleString()} matching
                      records out of{" "}
                      {totalPreviewRows.toLocaleString()} total records
                    </p>
                  </div>
                </div>

                {/* Search and Page Size */}
                <form
                  className="table-toolbar"
                  onSubmit={searchDataset}
                >
                  <input
                    type="text"
                    placeholder="Search customers, email, city..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />

                  <button type="submit" className="primary-btn">
                    Search
                  </button>

                  <select
                    value={pageSize}
                    onChange={(e) =>
                      changePageSize(Number(e.target.value))
                    }
                  >
                    <option value={20}>20 rows</option>
                    <option value={50}>50 rows</option>
                    <option value={100}>100 rows</option>
                  </select>
                </form>

                {/* Preview Table */}
                <div className="table-wrapper">
                  <table>
                    <thead>
                      <tr>
                        {preview.columns.map((column) => (
                          <th key={column}>{column}</th>
                        ))}
                      </tr>
                    </thead>

                    <tbody>
                      {preview.data.map((row, index) => (
                        <tr key={index}>
                          {preview.columns.map((column) => (
                            <td key={column}>
                              {String(row[column] ?? "")}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  {preview.data.length === 0 && (
                    <p className="empty-state">
                      No matching records found.
                    </p>
                  )}
                </div>

                {/* Pagination */}
                <div className="pagination">
                  <span>
                    Page {previewPage} of {totalPreviewPages}
                  </span>

                  <div>
                    <button
                      type="button"
                      disabled={previewPage <= 1}
                      onClick={() =>
                        changePreviewPage(previewPage - 1)
                      }
                    >
                      Previous
                    </button>

                    <button
                      type="button"
                      disabled={previewPage >= totalPreviewPages}
                      onClick={() =>
                        changePreviewPage(previewPage + 1)
                      }
                    >
                      Next
                    </button>
                  </div>
                </div>
              </section>
            )}
          </>
        )}
        {/* Dedicated workspace pages */}
        {selected && activeTab === "analytics" && (
          <AnalyticsPanel datasetId={selected.id} />
        )}

        {selected && activeTab === "insights" && (
          <InsightsPanel datasetId={selected.id} />
        )}

        {selected && activeTab === "visualizations" && (
          <VisualizationPanel datasetId={selected.id} />
        )}

        {selected && activeTab === "assistant" && (
          <AIAssistant datasetId={selected.id} />
        )}

        {selected && activeTab === "reports" && (
          <section className="section-card">
            <div className="section-heading">
              <div>
                <h3>Export dataset report</h3>
                <p>Generate a downloadable PDF report for {selected.filename}.</p>
              </div>
            </div>
            <ReportExportButton datasetId={selected.id} filename={selected.filename} />
          </section>
        )}

        {["analytics", "insights", "visualizations", "assistant", "reports"].includes(activeTab) && !selected && (
          <section className="section-card empty-state">
            <Database size={38} />
            <h3>Select a dataset first</h3>
            <p>Open a dataset from the Datasets page to use this workspace.</p>
            <button className="primary-btn" onClick={() => setActiveTab("datasets")}>Browse datasets</button>
          </section>
        )}

      </main>
    </div>
  );
}

// Statistics Card
function StatCard({ title, value, icon }) {
  return (
    <div className="stat-card">
      {icon && <div className="stat-icon">{icon}</div>}

      <p>{title}</p>

      <h2>{Number(value).toLocaleString()}</h2>
    </div>
  );
}

// Dataset Management Component
function DatasetSection({
  datasets,
  onOpen,
  onDelete,
  uploadDataset,
}) {
  return (
    <section className="section-card">
      <div className="section-heading">
        <div>
          <h3>Dataset Management</h3>
          <p>Upload and manage your business data.</p>
        </div>

        <label className="primary-btn upload-btn">
          <Upload size={17} />
          Upload Dataset

          <input
            type="file"
            accept=".csv,.xlsx"
            onChange={uploadDataset}
            hidden
          />
        </label>
      </div>

      {datasets.length === 0 ? (
        <div className="empty-state">
          <Database size={40} />

          <h3>No datasets found</h3>

          <p>Upload a CSV or XLSX file to get started.</p>
        </div>
      ) : (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Filename</th>
                <th>Rows</th>
                <th>Columns</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {datasets.map((dataset) => (
                <tr key={dataset.id}>
                  <td>
                    <div className="file-name">
                      <FileSpreadsheet size={18} />
                      {dataset.filename}
                    </div>
                  </td>

                  <td>{dataset.rows}</td>

                  <td>{dataset.columns}</td>

                  <td>
                    <div className="actions">
                      <button
                        title="View dataset"
                        onClick={() => onOpen(dataset)}
                      >
                        <Eye size={17} />
                      </button>

                      <button
                        title="Delete dataset"
                        className="danger"
                        onClick={() => onDelete(dataset.id)}
                      >
                        <Trash2 size={17} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}