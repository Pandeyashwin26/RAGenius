"""
Reports

Generate and export analytics reports.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import csv
import json
from io import StringIO, BytesIO

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate analytics reports"""
    
    def __init__(self, metrics_collector):
        self.metrics = metrics_collector
    
    def generate_daily_report(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Generate daily analytics report
        
        Args:
            date: Date for report (default: today)
        
        Returns:
            Report data
        """
        if date is None:
            date = datetime.now()
        
        report = {
            'report_type': 'daily',
            'date': date.strftime('%Y-%m-%d'),
            'generated_at': datetime.now().isoformat(),
            'metrics': {}
        }
        
        # User metrics
        dau = self.metrics.user_metrics.get_daily_active_users(date)
        report['metrics']['daily_active_users'] = dau
        
        # Query metrics (for this day)
        start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=1)
        
        with self.metrics.db.get_session() as session:
            from database.models import Query, Document, Feedback
            from sqlalchemy import func
            
            # Queries
            query_count = session.query(func.count(Query.id)).filter(
                Query.created_at >= start_date,
                Query.created_at < end_date
            ).scalar() or 0
            
            # Documents
            doc_count = session.query(func.count(Document.id)).filter(
                Document.created_at >= start_date,
                Document.created_at < end_date
            ).scalar() or 0
            
            # Feedback
            feedback_count = session.query(func.count(Feedback.id)).filter(
                Feedback.created_at >= start_date,
                Feedback.created_at < end_date
            ).scalar() or 0
            
            positive_feedback = session.query(func.count(Feedback.id)).filter(
                Feedback.created_at >= start_date,
                Feedback.created_at < end_date,
                Feedback.rating >= 4
            ).scalar() or 0
            
            report['metrics']['queries'] = {
                'total': query_count,
                'per_user': round(query_count / dau, 2) if dau > 0 else 0
            }
            
            report['metrics']['documents'] = {
                'uploaded': doc_count
            }
            
            report['metrics']['feedback'] = {
                'total': feedback_count,
                'positive': positive_feedback,
                'negative': feedback_count - positive_feedback,
                'satisfaction_rate': round((positive_feedback / feedback_count * 100), 2) if feedback_count > 0 else 0
            }
        
        # Cost analysis
        cost_stats = self.metrics.cost_metrics.get_cost_analysis(days=1)
        report['metrics']['costs'] = cost_stats
        
        return report
    
    def generate_weekly_report(self, start_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Generate weekly analytics report
        
        Args:
            start_date: Week start date (default: last Monday)
        
        Returns:
            Report data
        """
        if start_date is None:
            # Get last Monday
            today = datetime.now()
            start_date = today - timedelta(days=today.weekday())
        
        end_date = start_date + timedelta(days=7)
        
        report = {
            'report_type': 'weekly',
            'week_start': start_date.strftime('%Y-%m-%d'),
            'week_end': end_date.strftime('%Y-%m-%d'),
            'generated_at': datetime.now().isoformat(),
            'metrics': {}
        }
        
        # Collect metrics for the week
        all_metrics = self.metrics.collect_all_metrics(days=7)
        report['metrics'] = all_metrics
        
        # Add week-specific insights
        report['insights'] = self._generate_insights(all_metrics)
        
        return report
    
    def generate_monthly_report(self, year: int, month: int) -> Dict[str, Any]:
        """
        Generate monthly analytics report
        
        Args:
            year: Year
            month: Month (1-12)
        
        Returns:
            Report data
        """
        from calendar import monthrange
        
        days_in_month = monthrange(year, month)[1]
        
        report = {
            'report_type': 'monthly',
            'year': year,
            'month': month,
            'month_name': datetime(year, month, 1).strftime('%B'),
            'generated_at': datetime.now().isoformat(),
            'metrics': {}
        }
        
        # Monthly active users
        mau = self.metrics.user_metrics.get_monthly_active_users(year, month)
        report['metrics']['monthly_active_users'] = mau
        
        # Collect all metrics for the month
        all_metrics = self.metrics.collect_all_metrics(days=days_in_month)
        report['metrics'].update(all_metrics)
        
        # Add month-specific analysis
        report['analysis'] = {
            'total_queries': all_metrics['queries']['total_queries'],
            'total_documents': all_metrics['documents']['total_documents'],
            'total_cost': all_metrics['costs']['total_cost_usd'],
            'average_daily_users': round(mau / days_in_month, 2),
            'queries_per_user': round(
                all_metrics['queries']['total_queries'] / mau, 2
            ) if mau > 0 else 0
        }
        
        # Insights
        report['insights'] = self._generate_insights(all_metrics)
        
        return report
    
    def _generate_insights(self, metrics: Dict[str, Any]) -> List[str]:
        """
        Generate insights from metrics
        
        Args:
            metrics: Metrics data
        
        Returns:
            List of insight strings
        """
        insights = []
        
        # User engagement
        if metrics['users']['daily_active'] > 0:
            insights.append(
                f"Average session duration: {metrics['users']['average_session_duration']:.1f} minutes"
            )
        
        # Query success
        success_rate = metrics['queries']['success_rate']
        if success_rate >= 95:
            insights.append(f"Excellent query success rate: {success_rate:.1f}%")
        elif success_rate < 80:
            insights.append(f"⚠️ Low query success rate: {success_rate:.1f}% - needs attention")
        
        # Feedback
        if metrics['queries']['positive_feedback'] > 0:
            total_feedback = (
                metrics['queries']['positive_feedback'] + 
                metrics['queries']['negative_feedback']
            )
            satisfaction = (metrics['queries']['positive_feedback'] / total_feedback) * 100
            
            if satisfaction >= 80:
                insights.append(f"High user satisfaction: {satisfaction:.1f}%")
            else:
                insights.append(f"⚠️ User satisfaction below target: {satisfaction:.1f}%")
        
        # Costs
        avg_cost_per_query = metrics['costs']['average_cost_per_query']
        if avg_cost_per_query > 0.01:
            insights.append(f"⚠️ High cost per query: ${avg_cost_per_query:.4f}")
        
        # Popular document types
        if metrics['popular_document_types']:
            top_type = metrics['popular_document_types'][0]
            insights.append(f"Most popular document type: {top_type['file_type']} ({top_type['count']} files)")
        
        return insights
    
    def export_to_csv(self, report: Dict[str, Any], filepath: str):
        """
        Export report to CSV
        
        Args:
            report: Report data
            filepath: Output file path
        """
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow(['RAGenius Analytics Report'])
            writer.writerow(['Generated:', report['generated_at']])
            writer.writerow(['Report Type:', report['report_type']])
            writer.writerow([])
            
            # Metrics
            writer.writerow(['Metric', 'Value'])
            self._write_dict_to_csv(writer, report['metrics'], prefix='')
            
            # Insights
            if 'insights' in report:
                writer.writerow([])
                writer.writerow(['Insights'])
                for insight in report['insights']:
                    writer.writerow([insight])
        
        logger.info(f"Report exported to CSV: {filepath}")
    
    def _write_dict_to_csv(self, writer, data: Dict, prefix: str = ''):
        """
        Recursively write dictionary to CSV
        
        Args:
            writer: CSV writer
            data: Dictionary data
            prefix: Key prefix
        """
        for key, value in data.items():
            full_key = f"{prefix}{key}" if prefix else key
            
            if isinstance(value, dict):
                self._write_dict_to_csv(writer, value, f"{full_key}.")
            elif isinstance(value, list):
                # Skip lists in CSV export
                continue
            else:
                writer.writerow([full_key, value])
    
    def export_to_json(self, report: Dict[str, Any], filepath: str):
        """
        Export report to JSON
        
        Args:
            report: Report data
            filepath: Output file path
        """
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, default=str)
        
        logger.info(f"Report exported to JSON: {filepath}")
    
    def export_to_pdf(self, report: Dict[str, Any], filepath: str):
        """
        Export report to PDF
        
        Args:
            report: Report data
            filepath: Output file path
        """
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib import colors
            
            doc = SimpleDocTemplate(filepath, pagesize=letter)
            story = []
            styles = getSampleStyleSheet()
            
            # Title
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#2c3e50'),
                spaceAfter=30
            )
            
            story.append(Paragraph('RAGenius Analytics Report', title_style))
            story.append(Spacer(1, 0.2 * inch))
            
            # Report info
            story.append(Paragraph(f"<b>Report Type:</b> {report['report_type'].title()}", styles['Normal']))
            story.append(Paragraph(f"<b>Generated:</b> {report['generated_at']}", styles['Normal']))
            story.append(Spacer(1, 0.3 * inch))
            
            # Metrics section
            story.append(Paragraph('Key Metrics', styles['Heading2']))
            story.append(Spacer(1, 0.1 * inch))
            
            # Create metrics table
            metrics_data = [['Metric', 'Value']]
            self._flatten_metrics(report['metrics'], metrics_data)
            
            metrics_table = Table(metrics_data, colWidths=[4 * inch, 2 * inch])
            metrics_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(metrics_table)
            story.append(Spacer(1, 0.3 * inch))
            
            # Insights
            if 'insights' in report and report['insights']:
                story.append(Paragraph('Insights', styles['Heading2']))
                story.append(Spacer(1, 0.1 * inch))
                
                for insight in report['insights']:
                    story.append(Paragraph(f"• {insight}", styles['Normal']))
                    story.append(Spacer(1, 0.1 * inch))
            
            # Build PDF
            doc.build(story)
            logger.info(f"Report exported to PDF: {filepath}")
            
        except ImportError:
            logger.error("reportlab not installed. Install with: pip install reportlab")
            raise
        except Exception as e:
            logger.error(f"Error exporting to PDF: {e}")
            raise
    
    def _flatten_metrics(self, data: Dict, table_data: List, prefix: str = ''):
        """
        Flatten metrics dictionary for table
        
        Args:
            data: Metrics dictionary
            table_data: Table data list
            prefix: Key prefix
        """
        for key, value in data.items():
            if isinstance(value, dict):
                self._flatten_metrics(value, table_data, f"{prefix}{key}.")
            elif isinstance(value, list):
                # Skip lists
                continue
            else:
                full_key = f"{prefix}{key}".replace('_', ' ').title()
                table_data.append([full_key, str(value)])


def generate_daily_report(metrics_collector, date: Optional[datetime] = None) -> Dict[str, Any]:
    """
    Convenience function to generate daily report
    
    Args:
        metrics_collector: MetricsCollector instance
        date: Date for report (default: today)
    
    Returns:
        Report data
    """
    generator = ReportGenerator(metrics_collector)
    return generator.generate_daily_report(date)


def generate_monthly_report(metrics_collector, year: int, month: int) -> Dict[str, Any]:
    """
    Convenience function to generate monthly report
    
    Args:
        metrics_collector: MetricsCollector instance
        year: Year
        month: Month
    
    Returns:
        Report data
    """
    generator = ReportGenerator(metrics_collector)
    return generator.generate_monthly_report(year, month)


def export_to_csv(report: Dict[str, Any], filepath: str):
    """
    Convenience function to export to CSV
    
    Args:
        report: Report data
        filepath: Output file path
    """
    # Create temporary generator (doesn't need metrics_collector for export)
    class TempGenerator:
        def export_to_csv(self, report, filepath):
            ReportGenerator.export_to_csv(None, report, filepath)
    
    temp = TempGenerator()
    temp.export_to_csv(report, filepath)


def export_to_pdf(report: Dict[str, Any], filepath: str):
    """
    Convenience function to export to PDF
    
    Args:
        report: Report data
        filepath: Output file path
    """
    generator = ReportGenerator(None)
    generator.export_to_pdf(report, filepath)
