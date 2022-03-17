# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class SaleOrder(models.Model):
    _inherit = "sale.order"

    po_picking_planned_ids = fields.One2many('sale.order.picking.planner', 'sale_order_id', 'Planned delivery')
    view_toggle = fields.Selection(selection_add=[
        ('customerpo', _('Customer PO'))
    ])
