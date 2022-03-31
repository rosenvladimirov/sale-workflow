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
        res = super(StockLandedCost, self). \
            create_update_planning(partner_dest_id=partner_dest_id, sale_line_id=sale_line_id, picking_id=picking_id,
                                   qty=qty)
        if res and sale_line_id and len(sale_line_id.requested_date_ids.ids) > 0:
            for inx, record in enumerate(res):
                for po_date in sale_line_id.requested_date_ids:
                    # if inx == 0:
                    record.requested_date_id = po_date

                    # else:
                    #     new_record = record.copy()
                    #     new_record.requested_date_id = po_date
            return res
