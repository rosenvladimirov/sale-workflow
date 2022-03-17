# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from collections import defaultdict
from odoo.addons import decimal_precision as dp
from odoo import api, fields, models, _



class StockLandedCost(models.Model):
    _inherit = 'sale.order.picking.planner'

    requested_date_id = fields.Many2one(comodel_name="sale.order.line.dates",
                                        string="Requested dates plan")
    view_toggle = fields.Selection(selection_add=[
        ('customerpo', _('Customer PO'))
    ])

    @api.multi
    def create_update_planning(self, partner_dest_id=False, sale_line_id=False, picking_id=False, qty=0.0):
        res = super(StockLandedCost, self).\
            create_update_planning(partner_dest_id=partner_dest_id, sale_line_id=sale_line_id, picking_id=picking_id,
                                   qty=qty)
        if not res and sale_line_id and len(sale_line_id.requested_date_ids.ids) > 0:
            partners = partner_dest_id or self.env['res.partner']
            for partner in partners:
                for po_date in sale_line_id.requested_date_ids:
                    res = self.env['sale.order.picking.planner'].create({
                        'partner_id': partner.id,
                        'picking_id': picking_id and picking_id.id,
                        'product_id': sale_line_id.product_id.id,
                        'sale_qty': partner == partner_dest_id and sale_line_id.product_uom_qty or 0.0,
                        'sale_order_id': sale_line_id.order_id.id,
                        'requested_date_id': po_date.id,
                        'view_toggle': 'other',
                    })
        return res
