"""
Work order scheduler for BAM MCP Server.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from .models import WorkOrder, Schedule

logger = logging.getLogger(__name__)


class WorkOrderScheduler:
    """Scheduler for work orders."""
    
    def __init__(self):
        self.priority_weights = {
            'high': 3,
            'medium': 2,
            'low': 1
        }
    
    async def create_schedule(
        self,
        work_orders: List[WorkOrder],
        start_date: datetime,
        end_date: datetime,
        max_hours_per_day: float = 8.0
    ) -> List[Schedule]:
        """Create a schedule for work orders."""
        try:
            # Sort work orders by priority and due date
            sorted_orders = await self._sort_work_orders(work_orders)
            
            # Create schedule days
            schedules = []
            current_date = start_date
            
            while current_date <= end_date:
                # Skip weekends (optional)
                if current_date.weekday() < 5:  # Monday = 0, Friday = 4
                    schedule = Schedule(
                        date=current_date,
                        work_orders=[],
                        total_hours=0.0,
                        availability_hours=max_hours_per_day
                    )
                    schedules.append(schedule)
                
                current_date += timedelta(days=1)
            
            # Assign work orders to schedule days
            await self._assign_work_orders_to_schedules(sorted_orders, schedules)
            
            logger.info(f"Created schedule with {len(schedules)} days")
            return schedules
            
        except Exception as e:
            logger.error(f"Error creating schedule: {e}")
            return []
    
    async def _sort_work_orders(self, work_orders: List[WorkOrder]) -> List[WorkOrder]:
        """Sort work orders by priority and due date."""
        try:
            def sort_key(order):
                # Priority weight
                priority_score = self.priority_weights.get(order.priority, 2)
                
                # Due date urgency (days until due)
                if order.due_date:
                    days_until_due = (order.due_date - datetime.now()).days
                    due_score = max(0, 10 - days_until_due)  # More urgent = higher score
                else:
                    due_score = 0
                
                # Combine scores (higher = more urgent)
                return -(priority_score * 10 + due_score)
            
            return sorted(work_orders, key=sort_key)
            
        except Exception as e:
            logger.error(f"Error sorting work orders: {e}")
            return work_orders
    
    async def _assign_work_orders_to_schedules(
        self,
        work_orders: List[WorkOrder],
        schedules: List[Schedule]
    ):
        """Assign work orders to schedule days."""
        try:
            unassigned_orders = work_orders.copy()
            
            for order in work_orders:
                assigned = False
                
                # Try to assign to the earliest available day
                for schedule in schedules:
                    hours_needed = order.estimated_hours or 2.0
                    
                    # Check if there's enough capacity
                    if schedule.total_hours + hours_needed <= schedule.availability_hours:
                        # Check if due date allows assignment to this day
                        if order.due_date and schedule.date > order.due_date:
                            continue
                        
                        # Assign the order
                        schedule.work_orders.append(order)
                        schedule.total_hours += hours_needed
                        unassigned_orders.remove(order)
                        assigned = True
                        break
                
                if not assigned:
                    # Try to assign to any day with capacity, even if it exceeds due date
                    for schedule in schedules:
                        hours_needed = order.estimated_hours or 2.0
                        
                        if schedule.total_hours + hours_needed <= schedule.availability_hours * 1.2:  # Allow 20% overtime
                            schedule.work_orders.append(order)
                            schedule.total_hours += hours_needed
                            unassigned_orders.remove(order)
                            assigned = True
                            break
                
                if not assigned:
                    logger.warning(f"Could not assign work order {order.id} to any schedule day")
            
            logger.info(f"Assigned {len(work_orders) - len(unassigned_orders)} work orders")
            if unassigned_orders:
                logger.warning(f"{len(unassigned_orders)} work orders could not be assigned")
                
        except Exception as e:
            logger.error(f"Error assigning work orders to schedules: {e}")
    
    async def optimize_schedule(self, schedules: List[Schedule]) -> List[Schedule]:
        """Optimize the schedule by balancing workload."""
        try:
            # Simple load balancing - move work orders from overloaded days to underloaded days
            for i, schedule in enumerate(schedules):
                if schedule.total_hours > schedule.availability_hours:
                    # Find orders that can be moved
                    movable_orders = []
                    for order in schedule.work_orders:
                        if not order.due_date or order.due_date > schedule.date:
                            movable_orders.append(order)
                    
                    # Try to move orders to later days
                    for order in movable_orders:
                        for j in range(i + 1, len(schedules)):
                            target_schedule = schedules[j]
                            hours_needed = order.estimated_hours or 2.0
                            
                            if target_schedule.total_hours + hours_needed <= target_schedule.availability_hours:
                                # Move the order
                                schedule.work_orders.remove(order)
                                schedule.total_hours -= hours_needed
                                target_schedule.work_orders.append(order)
                                target_schedule.total_hours += hours_needed
                                break
                        
                        # Stop if we've balanced the schedule
                        if schedule.total_hours <= schedule.availability_hours:
                            break
            
            return schedules
            
        except Exception as e:
            logger.error(f"Error optimizing schedule: {e}")
            return schedules
    
    async def get_schedule_conflicts(self, schedules: List[Schedule]) -> List[Dict]:
        """Identify scheduling conflicts."""
        try:
            conflicts = []
            
            for schedule in schedules:
                # Check for overloaded days
                if schedule.total_hours > schedule.availability_hours:
                    conflicts.append({
                        'type': 'overloaded',
                        'date': schedule.date.isoformat(),
                        'hours_scheduled': schedule.total_hours,
                        'hours_available': schedule.availability_hours,
                        'overtime_hours': schedule.total_hours - schedule.availability_hours
                    })
                
                # Check for overdue work orders
                overdue_orders = [
                    order for order in schedule.work_orders
                    if order.due_date and schedule.date > order.due_date
                ]
                
                for order in overdue_orders:
                    conflicts.append({
                        'type': 'overdue',
                        'date': schedule.date.isoformat(),
                        'work_order_id': order.id,
                        'work_order_title': order.title,
                        'due_date': order.due_date.isoformat(),
                        'days_overdue': (schedule.date - order.due_date).days
                    })
            
            return conflicts
            
        except Exception as e:
            logger.error(f"Error getting schedule conflicts: {e}")
            return []
    
    async def get_schedule_statistics(self, schedules: List[Schedule]) -> Dict:
        """Get statistics about the schedule."""
        try:
            total_work_orders = sum(len(schedule.work_orders) for schedule in schedules)
            total_scheduled_hours = sum(schedule.total_hours for schedule in schedules)
            total_available_hours = sum(schedule.availability_hours for schedule in schedules)
            
            utilization = (total_scheduled_hours / total_available_hours * 100) if total_available_hours > 0 else 0
            
            # Count by priority
            priority_counts = {'high': 0, 'medium': 0, 'low': 0}
            for schedule in schedules:
                for order in schedule.work_orders:
                    priority_counts[order.priority] = priority_counts.get(order.priority, 0) + 1
            
            # Count by status
            status_counts = {}
            for schedule in schedules:
                for order in schedule.work_orders:
                    status_counts[order.status] = status_counts.get(order.status, 0) + 1
            
            return {
                'total_days': len(schedules),
                'total_work_orders': total_work_orders,
                'total_scheduled_hours': total_scheduled_hours,
                'total_available_hours': total_available_hours,
                'utilization_percentage': round(utilization, 2),
                'priority_distribution': priority_counts,
                'status_distribution': status_counts,
                'average_orders_per_day': round(total_work_orders / len(schedules), 2) if schedules else 0,
                'average_hours_per_day': round(total_scheduled_hours / len(schedules), 2) if schedules else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting schedule statistics: {e}")
            return {}