# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.exceptions import UserError

import logging

_logger = logging.getLogger(__name__)


class ProcurementGroup(models.Model):
    _inherit = 'procurement.group'

    @api.model
    def run(self, product_id, product_qty, product_uom, location_id, name, origin, values):
        if values.get('sale_line_id') and values.get('partner_dest_id'):
            sale_line_id = self.env['sale.order.line'].browse(values['sale_line_id'])
            partner_dest_id = values['partner_dest_id']
            planned_id = sale_line_id.order_id.picking_planned_ids. \
                filtered(lambda r: r.product_id == sale_line_id.product_id and r.sale_order_id == sale_line_id.order_id and r.partner_id == partner_dest_id)
            if not planned_id:
                # !!! to fix in uom qty !!!
                self.env['sale.order.picking.planner'].create_update_planning(partner_dest_id, sale_line_id)
            else:
                planned_id.create_update_planning(qty=sale_line_id.product_uom_qty)
        return super(ProcurementGroup, self).run(product_id, product_qty, product_uom, location_id, name, origin, values)
