# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from itertools import groupby

from odoo import api, fields, models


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
                                qty=line.p)
                else:
                    if result.picking_id:
                        self.env['sale.order.picking.planner'].create_update_planning(
                            partner_dest_id=result.picking_id.partner_id,
                            sale_line_id=line,
                            picking_id=result.picking_id)
        return res
