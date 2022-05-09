# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class StockMove(models.Model):
    _inherit = "stock.move"

    ref_description = fields.Text(string='Ref Description', compute='_compute_ref_description', store=True)
    sale_id = fields.Many2one(related="picking_id.sale_id", string="Sales Order")
    purchase_id = fields.Many2one(related="picking_id.purchase_id", string="Purchase Order")

    @api.depends('purchase_line_id', 'sale_line_id')
    def _compute_ref_description(self):
        for record in self:
            if record.purchase_line_id:
                record.ref_description = record.purchase_line_id.name
            elif record.sale_line_id:
                record.ref_description = record.sale_line_id.name


    @api.onchange('ref_description')
    def on_change_ref_description(self):
        if self.ref_description:
            for line in self.move_line_ids:
                if not line.ref_description and self.ref_description:
                    line.ref_description = self.ref_description


class ProcurementRule(models.Model):
    _inherit = 'procurement.rule'

    def _get_stock_move_values(self, product_id, product_qty, product_uom, location_id, name, origin, values, group_id):
        result = super(ProcurementRule, self)._get_stock_move_values(product_id, product_qty, product_uom, location_id, name, origin, values, group_id)
        if values.get('ref_description', False):
            result['ref_description'] = values['ref_description']
        return result
