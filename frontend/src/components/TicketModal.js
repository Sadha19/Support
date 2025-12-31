import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from './ui/dialog';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select';
import { toast } from 'sonner';
import { Upload } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function TicketModal({ isOpen, onClose, ticket }) {
  const [formData, setFormData] = useState({
    date: '',
    contact_mode: 'WhatsApp',
    status: 'Open',
    problem_reported_time: '',
    responded_time: '',
    time_spent_to_resolve: '',
    partner_name: '',
    issue_reported_by: '',
    project: '',
    issue_category: 'AC',
    root_cause: 'Third Party Device',
    problem_statement: '',
    remarks: ''
  });
  const [files, setFiles] = useState([]);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (ticket) {
      setFormData({
        date: ticket.date || '',
        contact_mode: ticket.contact_mode || 'WhatsApp',
        status: ticket.status || 'Open',
        problem_reported_time: ticket.problem_reported_time || '',
        responded_time: ticket.responded_time || '',
        time_spent_to_resolve: ticket.time_spent_to_resolve || '',
        partner_name: ticket.partner_name || '',
        issue_reported_by: ticket.issue_reported_by || '',
        project: ticket.project || '',
        issue_category: ticket.issue_category || 'AC',
        root_cause: ticket.root_cause || 'Third Party Device',
        problem_statement: ticket.problem_statement || '',
        remarks: ticket.remarks || ''
      });
    } else {
      // Reset form for new ticket
      const today = new Date();
      const dateStr = `${String(today.getMonth() + 1).padStart(2, '0')}/${String(today.getDate()).padStart(2, '0')}/${today.getFullYear()}`;
      setFormData({
        date: dateStr,
        contact_mode: 'WhatsApp',
        status: 'Open',
        problem_reported_time: '',
        responded_time: '',
        time_spent_to_resolve: '',
        partner_name: '',
        issue_reported_by: '',
        project: '',
        issue_category: 'AC',
        root_cause: 'Third Party Device',
        problem_statement: '',
        remarks: ''
      });
      setFiles([]);
    }
  }, [ticket, isOpen]);

  const handleChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const handleFileChange = (e) => {
    setFiles(Array.from(e.target.files));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const formDataToSend = new FormData();
      
      // Append all form fields
      Object.keys(formData).forEach(key => {
        formDataToSend.append(key, formData[key]);
      });

      // Append files
      files.forEach(file => {
        formDataToSend.append('files', file);
      });

      if (ticket) {
        // Update existing ticket
        await axios.put(`${API}/tickets/${ticket.id}`, formDataToSend, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        toast.success('Ticket updated successfully');
      } else {
        // Create new ticket
        await axios.post(`${API}/tickets`, formDataToSend, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        toast.success('Ticket created successfully');
      }

      onClose(true); // true to trigger refresh
    } catch (error) {
      console.error('Failed to save ticket:', error);
      toast.error('Failed to save ticket');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={() => onClose(false)}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto rounded-sm" data-testid="ticket-modal">
        <DialogHeader>
          <DialogTitle className="text-2xl" data-testid="modal-title">
            {ticket ? 'Edit Ticket' : 'New Ticket'}
          </DialogTitle>
          <DialogDescription>
            {ticket ? 'Update ticket information' : 'Create a new support ticket'}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit}>
          <div className="grid grid-cols-2 gap-4 py-4">
            {/* Date */}
            <div className="space-y-2">
              <Label htmlFor="date" className="text-xs uppercase tracking-wider">Date</Label>
              <Input
                id="date"
                value={formData.date}
                onChange={(e) => handleChange('date', e.target.value)}
                placeholder="MM/DD/YYYY"
                required
                className="rounded-sm"
                data-testid="ticket-date-input"
              />
            </div>

            {/* Contact Mode */}
            <div className="space-y-2">
              <Label htmlFor="contact_mode" className="text-xs uppercase tracking-wider">Contact Mode</Label>
              <Select value={formData.contact_mode} onValueChange={(value) => handleChange('contact_mode', value)}>
                <SelectTrigger className="rounded-sm" data-testid="contact-mode-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="WhatsApp">WhatsApp</SelectItem>
                  <SelectItem value="Call">Call</SelectItem>
                  <SelectItem value="Email">Email</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Status */}
            <div className="space-y-2">
              <Label htmlFor="status" className="text-xs uppercase tracking-wider">Status</Label>
              <Select value={formData.status} onValueChange={(value) => handleChange('status', value)}>
                <SelectTrigger className="rounded-sm" data-testid="status-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Open">Open</SelectItem>
                  <SelectItem value="In Progress">In Progress</SelectItem>
                  <SelectItem value="Resolved">Resolved</SelectItem>
                  <SelectItem value="Closed">Closed</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Problem Reported Time */}
            <div className="space-y-2">
              <Label htmlFor="problem_reported_time" className="text-xs uppercase tracking-wider">Problem Reported Time</Label>
              <Input
                id="problem_reported_time"
                value={formData.problem_reported_time}
                onChange={(e) => handleChange('problem_reported_time', e.target.value)}
                placeholder="6:10 PM"
                required
                className="rounded-sm"
                data-testid="problem-reported-time-input"
              />
            </div>

            {/* Responded Time */}
            <div className="space-y-2">
              <Label htmlFor="responded_time" className="text-xs uppercase tracking-wider">Responded Time</Label>
              <Input
                id="responded_time"
                value={formData.responded_time}
                onChange={(e) => handleChange('responded_time', e.target.value)}
                placeholder="6:25 PM"
                required
                className="rounded-sm"
                data-testid="responded-time-input"
              />
            </div>

            {/* Time Spent to Resolve */}
            <div className="space-y-2">
              <Label htmlFor="time_spent_to_resolve" className="text-xs uppercase tracking-wider">Time Spent to Resolve</Label>
              <Input
                id="time_spent_to_resolve"
                value={formData.time_spent_to_resolve}
                onChange={(e) => handleChange('time_spent_to_resolve', e.target.value)}
                placeholder="45 mins"
                required
                className="rounded-sm"
                data-testid="time-spent-input"
              />
            </div>

            {/* Partner Name */}
            <div className="space-y-2">
              <Label htmlFor="partner_name" className="text-xs uppercase tracking-wider">Partner Name</Label>
              <Input
                id="partner_name"
                value={formData.partner_name}
                onChange={(e) => handleChange('partner_name', e.target.value)}
                placeholder="ABC Corp"
                required
                className="rounded-sm"
                data-testid="partner-name-input"
              />
            </div>

            {/* Issue Reported By */}
            <div className="space-y-2">
              <Label htmlFor="issue_reported_by" className="text-xs uppercase tracking-wider">Issue Reported By</Label>
              <Input
                id="issue_reported_by"
                value={formData.issue_reported_by}
                onChange={(e) => handleChange('issue_reported_by', e.target.value)}
                placeholder="John Doe"
                required
                className="rounded-sm"
                data-testid="issue-reported-by-input"
              />
            </div>

            {/* Project */}
            <div className="space-y-2">
              <Label htmlFor="project" className="text-xs uppercase tracking-wider">Project</Label>
              <Input
                id="project"
                value={formData.project}
                onChange={(e) => handleChange('project', e.target.value)}
                placeholder="Smart Home"
                required
                className="rounded-sm"
                data-testid="project-input"
              />
            </div>

            {/* Issue Category */}
            <div className="space-y-2">
              <Label htmlFor="issue_category" className="text-xs uppercase tracking-wider">Issue Category</Label>
              <Select value={formData.issue_category} onValueChange={(value) => handleChange('issue_category', value)}>
                <SelectTrigger className="rounded-sm" data-testid="issue-category-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="AC">AC</SelectItem>
                  <SelectItem value="FM">FM</SelectItem>
                  <SelectItem value="PCU">PCU</SelectItem>
                  <SelectItem value="TV">TV</SelectItem>
                  <SelectItem value="Application">Application</SelectItem>
                  <SelectItem value="AVR">AVR</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Root Cause */}
            <div className="space-y-2">
              <Label htmlFor="root_cause" className="text-xs uppercase tracking-wider">Root Cause</Label>
              <Select value={formData.root_cause} onValueChange={(value) => handleChange('root_cause', value)}>
                <SelectTrigger className="rounded-sm" data-testid="root-cause-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Third Party Device">Third Party Device</SelectItem>
                  <SelectItem value="Package">Package</SelectItem>
                  <SelectItem value="Configuration">Configuration</SelectItem>
                  <SelectItem value="Driver">Driver</SelectItem>
                  <SelectItem value="iOS">iOS</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Problem Statement */}
            <div className="col-span-2 space-y-2">
              <Label htmlFor="problem_statement" className="text-xs uppercase tracking-wider">Problem Statement</Label>
              <Textarea
                id="problem_statement"
                value={formData.problem_statement}
                onChange={(e) => handleChange('problem_statement', e.target.value)}
                placeholder="AC not responding to commands"
                required
                className="rounded-sm min-h-24"
                data-testid="problem-statement-textarea"
              />
            </div>

            {/* Remarks */}
            <div className="col-span-2 space-y-2">
              <Label htmlFor="remarks" className="text-xs uppercase tracking-wider">Remarks</Label>
              <Textarea
                id="remarks"
                value={formData.remarks}
                onChange={(e) => handleChange('remarks', e.target.value)}
                placeholder="Device firmware updated"
                className="rounded-sm min-h-24"
                data-testid="remarks-textarea"
              />
            </div>

            {/* File Upload */}
            <div className="col-span-2 space-y-2">
              <Label htmlFor="files" className="text-xs uppercase tracking-wider">Attachments</Label>
              <div className="flex items-center gap-2">
                <Input
                  id="files"
                  type="file"
                  multiple
                  onChange={handleFileChange}
                  className="rounded-sm"
                  data-testid="file-input"
                />
                <Upload className="w-4 h-4 text-muted-foreground" />
              </div>
              {files.length > 0 && (
                <p className="text-xs text-muted-foreground">
                  {files.length} file(s) selected
                </p>
              )}
            </div>
          </div>

          <DialogFooter className="gap-2">
            <Button 
              type="button" 
              variant="outline" 
              onClick={() => onClose(false)} 
              className="rounded-sm"
              data-testid="cancel-button"
            >
              Cancel
            </Button>
            <Button 
              type="submit" 
              className="rounded-sm bg-primary hover:bg-primary/90" 
              disabled={isSubmitting}
              data-testid="save-ticket-button"
            >
              {isSubmitting ? 'Saving...' : ticket ? 'Update Ticket' : 'Create Ticket'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
