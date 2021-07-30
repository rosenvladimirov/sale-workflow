# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, tools, _
from odoo.exceptions import Warning as UserWarning, UserError


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _update_reserved_quantity(self, need, available_quantity,
                                  location_id, lot_id=None,
                                  package_id=None, owner_id=None,
                                  strict=True):
        if self.sale_line_id.lot_id and lot_id and lot_id != self.sale_line_id.lot_id:
            raise UserWarning("Lot %s is already listed in the Sales Order, but you are trying to replace it.\n"
                              "If necessary, please replace this in the order %s..." % (self.sale_line_id.lot_id.name, lot_id.name))
        if not lot_id and self.sale_line_id.lot_id:
            lot_id = self.sale_line_id.lot_id
        return super()._update_reserved_quantity(
            need, available_quantity, location_id, lot_id=lot_id,
            package_id=package_id, owner_id=owner_id, strict=strict)

    def _prepare_move_line_vals(self, quantity=None, reserved_quant=None):
        vals = super()._prepare_move_line_vals(
            quantity=quantity, reserved_quant=reserved_quant)
        lot = self.sale_line_id.lot_id
        if reserved_quant and lot:
            vals['lot_id'] = lot.id
        return vals
