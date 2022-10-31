# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models
import logging
_logger = logging.getLogger(__name__)


class StockMove(models.Model):
    _inherit = "stock.move"

    def _action_done(self):
        res = super(StockMove, self)._action_done()
        for result in res:
            for line in result.mapped('sale_line_id').sudo():
                order_id = line.order_id
                planned_ids = order_id.picking_planned_ids.filtered(lambda r: r.product_id == result.product_id)
                if len(planned_ids.ids) > 0:
                    for planned in planned_ids:
                        if not planned.partner_id or not result.picking_id.partner_id:
                            planned.create_update_planning(partner_dest_id=result.picking_id.partner_id,
                                                           picking_id=result.picking_id)
                        elif planned.partner_id != result.picking_id.partner_id:
                            self.env['sale.order.picking.planner'].create_update_planning(
                                partner_dest_id=result.picking_id.partner_id,
                                sale_line_id=line,
                                picking_id=result.picking_id,
                                qty=sum([x.quantity_done for x in result.picking_id.move_lines]))
                else:
                    if result.picking_id:
                        self.env['sale.order.picking.planner'].create_update_planning(
                            partner_dest_id=result.picking_id.partner_id,
                            sale_line_id=line,
                            picking_id=result.picking_id)
        return res


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    @api.multi
    def write(self, vals):
        if 'location_id' in vals or '':
            for record in self:
                for line in record.move_lines.filtered(lambda r: r.state not in ('done', 'cancel')):
                    _logger.info("LOCATION LINE %s" % line.location_id)
                    if 'location_id' in vals and vals['location_id']:
                        line.update({'location_id': vals['location_id']})
                    if 'location_dest_id' in vals and vals['location_dest_id']:
                        line.update({'location_dest_id': vals['location_dest_id']})
        return super(StockPicking, self).write(vals)
