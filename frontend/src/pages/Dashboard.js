import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/card';
import { 
  Select, 
  SelectContent, 
  SelectItem, 
  SelectTrigger, 
  SelectValue 
} from '../components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../components/ui/table';
import {
  PieChart, Pie, BarChart, Bar, Cell, XAxis, YAxis, CartesianGrid, 
  Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import { 
  Ticket, Search, Plus, LogOut, Eye, Pencil, Trash2, 
  Download, Filter, TicketCheck, Clock, CheckCircle2, AlertCircle
} from 'lucide-react';
import { toast } from 'sonner';
import TicketModal from '../components/TicketModal';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const COLORS = ['#4F46E5', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6'];

export default function Dashboard() {
  const { user, logout } = useAuth();
  const [stats, setStats] = useState({
    total_tickets: 0,
    open_issues: 0,
    in_progress: 0,
    resolved: 0,
    closed: 0
  });
  const [tickets, setTickets] = useState([]);
  const [chartsData, setChartsData] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingTicket, setEditingTicket] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  
  // Filters
  const [monthFilter, setMonthFilter] = useState('');
  const [yearFilter, setYearFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [partnerFilter, setPartnerFilter] = useState('');
  const [modeFilter, setModeFilter] = useState('');

  useEffect(() => {
    fetchData();
  }, [monthFilter, yearFilter, statusFilter, categoryFilter, partnerFilter, modeFilter]);

  const fetchData = async () => {
    try {
      const [statsRes, ticketsRes, chartsRes] = await Promise.all([
        axios.get(`${API}/analytics/dashboard`),
        axios.get(`${API}/tickets`, {
          params: {
            month: monthFilter || undefined,
            year: yearFilter || undefined,
            status_filter: statusFilter || undefined,
            category: categoryFilter || undefined,
            partner: partnerFilter || undefined,
            mode: modeFilter || undefined
          }
        }),
        axios.get(`${API}/analytics/charts`)
      ]);

      setStats(statsRes.data);
      setTickets(ticketsRes.data);
      setChartsData(chartsRes.data);
    } catch (error) {
      console.error('Failed to fetch data:', error);
      toast.error('Failed to load data');
    }
  };

  const handleCreateTicket = () => {
    setEditingTicket(null);
    setIsModalOpen(true);
  };

  const handleEditTicket = (ticket) => {
    setEditingTicket(ticket);
    setIsModalOpen(true);
  };

  const handleDeleteTicket = async (ticketId) => {
    if (!window.confirm('Are you sure you want to delete this ticket?')) return;

    try {
      await axios.delete(`${API}/tickets/${ticketId}`);
      toast.success('Ticket deleted successfully');
      fetchData();
    } catch (error) {
      console.error('Failed to delete ticket:', error);
      toast.error('Failed to delete ticket');
    }
  };

  const handleExport = async () => {
    try {
      const params = new URLSearchParams();
      if (monthFilter) params.append('month', monthFilter);
      if (yearFilter) params.append('year', yearFilter);

      const response = await axios.get(`${API}/export/tickets?${params.toString()}`, {
        responseType: 'blob'
      });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `tickets_${monthFilter || 'all'}_${yearFilter || new Date().getFullYear()}.xlsx`);
      document.body.appendChild(link);
      link.click();
      link.remove();

      toast.success('Export successful');
    } catch (error) {
      console.error('Failed to export:', error);
      toast.error('Failed to export tickets');
    }
  };

  const handleModalClose = (shouldRefresh) => {
    setIsModalOpen(false);
    setEditingTicket(null);
    if (shouldRefresh) {
      fetchData();
    }
  };

  const filteredTickets = tickets.filter(ticket =>
    ticket.ticket_number?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    ticket.partner_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    ticket.issue_category?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    ticket.status?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Prepare chart data
  const categoryChartData = chartsData ? 
    Object.entries(chartsData.issues_by_category).map(([name, value]) => ({ name, value })) : [];
  
  const statusChartData = chartsData ? 
    Object.entries(chartsData.status_distribution).map(([name, value]) => ({ name, value })) : [];
  
  const rootCauseChartData = chartsData ? 
    Object.entries(chartsData.root_cause_analysis).map(([name, value]) => ({ name, value })) : [];
  
  const modeChartData = chartsData ? 
    Object.entries(chartsData.contact_mode).map(([name, value]) => ({ name, value })) : [];
  
  const partnerChartData = chartsData ? 
    Object.entries(chartsData.tickets_by_partner).map(([name, value]) => ({ name, value })) : [];

  const StatCard = ({ title, value, subtitle, icon: Icon, color }) => (
    <Card className="rounded-sm border shadow-sm hover:border-primary/50 transition-colors duration-200" data-testid={`stat-card-${title.toLowerCase().replace(/\s+/g, '-')}`}>
      <CardContent className="p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">{title}</p>
            <p className="text-3xl font-mono font-bold tracking-tighter mt-2" data-testid={`stat-value-${title.toLowerCase().replace(/\s+/g, '-')}`}>{value}</p>
            {subtitle && <p className="text-xs text-muted-foreground mt-1">{subtitle}</p>}
          </div>
          <div className={`p-3 rounded-sm ${color}`}>
            <Icon className="w-6 h-6" />
          </div>
        </div>
      </CardContent>
    </Card>
  );

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card backdrop-blur-xl sticky top-0 z-50">
        <div className="p-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="bg-primary rounded-sm p-2">
                <Ticket className="w-6 h-6 text-primary-foreground" data-testid="header-icon" />
              </div>
              <div>
                <h1 className="text-2xl font-bold tracking-tight" data-testid="header-title">Support Tracker</h1>
                <p className="text-sm text-muted-foreground">Manage your support tickets</p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                <Input
                  placeholder="Search tickets..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10 w-64 rounded-sm"
                  data-testid="search-input"
                />
              </div>
              
              <Button 
                onClick={handleCreateTicket} 
                className="rounded-sm bg-primary hover:bg-primary/90"
                data-testid="new-ticket-button"
              >
                <Plus className="w-4 h-4 mr-2" />
                New Ticket
              </Button>

              <Button 
                variant="outline" 
                onClick={logout} 
                className="rounded-sm"
                data-testid="logout-button"
              >
                <LogOut className="w-4 h-4 mr-2" />
                Logout
              </Button>
            </div>
          </div>
        </div>
      </header>

      <main className="p-6">
        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <StatCard
            title="Total Tickets"
            value={stats.total_tickets}
            subtitle={`${((stats.resolved / stats.total_tickets) * 100 || 0).toFixed(0)}% from last month`}
            icon={TicketCheck}
            color="bg-blue-50 text-blue-600 dark:bg-blue-950 dark:text-blue-400"
          />
          <StatCard
            title="Open Issues"
            value={stats.open_issues}
            icon={AlertCircle}
            color="bg-red-50 text-red-600 dark:bg-red-950 dark:text-red-400"
          />
          <StatCard
            title="In Progress"
            value={stats.in_progress}
            icon={Clock}
            color="bg-amber-50 text-amber-600 dark:bg-amber-950 dark:text-amber-400"
          />
          <StatCard
            title="Resolved"
            value={stats.resolved}
            icon={CheckCircle2}
            color="bg-green-50 text-green-600 dark:bg-green-950 dark:text-green-400"
          />
        </div>

        {/* Charts Section */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          {/* Issues by Category */}
          <Card className="rounded-sm border shadow-sm" data-testid="issues-by-category-chart">
            <CardHeader>
              <CardTitle className="text-lg">Issues by Category</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={categoryChartData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={2}
                    dataKey="value"
                    label
                  >
                    {categoryChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Status Distribution */}
          <Card className="rounded-sm border shadow-sm" data-testid="status-distribution-chart">
            <CardHeader>
              <CardTitle className="text-lg">Status Distribution</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={statusChartData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis type="number" />
                  <YAxis dataKey="name" type="category" width={80} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#10B981" radius={[0, 2, 2, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Root Cause Analysis */}
          <Card className="rounded-sm border shadow-sm" data-testid="root-cause-chart">
            <CardHeader>
              <CardTitle className="text-lg">Root Cause Analysis</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={rootCauseChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="value" fill="#4F46E5" radius={[2, 2, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
          {/* Contact Mode */}
          <Card className="rounded-sm border shadow-sm" data-testid="contact-mode-chart">
            <CardHeader>
              <CardTitle className="text-lg">Contact Mode</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={modeChartData}
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    dataKey="value"
                    label
                  >
                    {modeChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Tickets by Partner */}
          <Card className="rounded-sm border shadow-sm" data-testid="tickets-by-partner-chart">
            <CardHeader>
              <CardTitle className="text-lg">Tickets by Partner</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={partnerChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="value" fill="#06B6D4" radius={[2, 2, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>

        {/* Filters and Table */}
        <Card className="rounded-sm border shadow-sm" data-testid="tickets-table-card">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg">All Tickets</CardTitle>
              <div className="flex items-center gap-2">
                <Button 
                  variant="outline" 
                  size="sm" 
                  onClick={handleExport} 
                  className="rounded-sm"
                  data-testid="export-button"
                >
                  <Download className="w-4 h-4 mr-2" />
                  Export
                </Button>
              </div>
            </div>
            
            {/* Filters */}
            <div className="flex flex-wrap gap-2 mt-4">
              <Select value={monthFilter} onValueChange={setMonthFilter}>
                <SelectTrigger className="w-32 rounded-sm" data-testid="month-filter">
                  <SelectValue placeholder="All Months" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All Months</SelectItem>
                  <SelectItem value="01">January</SelectItem>
                  <SelectItem value="02">February</SelectItem>
                  <SelectItem value="03">March</SelectItem>
                  <SelectItem value="04">April</SelectItem>
                  <SelectItem value="05">May</SelectItem>
                  <SelectItem value="06">June</SelectItem>
                  <SelectItem value="07">July</SelectItem>
                  <SelectItem value="08">August</SelectItem>
                  <SelectItem value="09">September</SelectItem>
                  <SelectItem value="10">October</SelectItem>
                  <SelectItem value="11">November</SelectItem>
                  <SelectItem value="12">December</SelectItem>
                </SelectContent>
              </Select>

              <Select value={yearFilter} onValueChange={setYearFilter}>
                <SelectTrigger className="w-28 rounded-sm" data-testid="year-filter">
                  <SelectValue placeholder="Year" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All Years</SelectItem>
                  <SelectItem value="2025">2025</SelectItem>
                  <SelectItem value="2024">2024</SelectItem>
                  <SelectItem value="2023">2023</SelectItem>
                </SelectContent>
              </Select>

              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-32 rounded-sm" data-testid="status-filter">
                  <SelectValue placeholder="All Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All Status</SelectItem>
                  <SelectItem value="Open">Open</SelectItem>
                  <SelectItem value="In Progress">In Progress</SelectItem>
                  <SelectItem value="Resolved">Resolved</SelectItem>
                  <SelectItem value="Closed">Closed</SelectItem>
                </SelectContent>
              </Select>

              <Select value={modeFilter} onValueChange={setModeFilter}>
                <SelectTrigger className="w-32 rounded-sm" data-testid="mode-filter">
                  <SelectValue placeholder="All Modes" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All Modes</SelectItem>
                  <SelectItem value="WhatsApp">WhatsApp</SelectItem>
                  <SelectItem value="Call">Call</SelectItem>
                  <SelectItem value="Email">Email</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Ticket #</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Contact</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Category</TableHead>
                    <TableHead>Root Cause</TableHead>
                    <TableHead>Partner</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredTickets.map((ticket) => (
                    <TableRow key={ticket.id} data-testid={`ticket-row-${ticket.ticket_number}`}>
                      <TableCell className="font-mono font-medium">{ticket.ticket_number}</TableCell>
                      <TableCell>{ticket.date}</TableCell>
                      <TableCell>{ticket.contact_mode}</TableCell>
                      <TableCell>
                        <span className={`inline-flex items-center px-2 py-1 rounded-sm text-xs font-medium ${
                          ticket.status === 'Resolved' ? 'bg-green-50 text-green-700 dark:bg-green-950 dark:text-green-400' :
                          ticket.status === 'In Progress' ? 'bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-400' :
                          ticket.status === 'Open' ? 'bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-400' :
                          'bg-gray-50 text-gray-700 dark:bg-gray-950 dark:text-gray-400'
                        }`}>
                          {ticket.status}
                        </span>
                      </TableCell>
                      <TableCell>{ticket.issue_category}</TableCell>
                      <TableCell>{ticket.root_cause}</TableCell>
                      <TableCell>{ticket.partner_name}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleEditTicket(ticket)}
                            className="rounded-sm"
                            data-testid={`edit-ticket-${ticket.ticket_number}`}
                          >
                            <Pencil className="w-4 h-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleDeleteTicket(ticket.id)}
                            className="rounded-sm text-destructive hover:text-destructive"
                            data-testid={`delete-ticket-${ticket.ticket_number}`}
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                  {filteredTickets.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={8} className="text-center py-8 text-muted-foreground">
                        No tickets found
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      </main>

      {/* Ticket Modal */}
      <TicketModal
        isOpen={isModalOpen}
        onClose={handleModalClose}
        ticket={editingTicket}
      />
    </div>
  );
}
